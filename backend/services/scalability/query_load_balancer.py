"""Query Load Balancer for intelligent routing and distribution.

This module provides advanced load balancing capabilities for database queries,
including read/write splitting, replica selection, and health-aware routing.
"""

import asyncio
import random
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Any, Tuple, Set
from uuid import UUID
import structlog
import sqlparse
from collections import defaultdict
import hashlib

logger = structlog.get_logger()


class QueryType(Enum):
    """Types of database queries for routing decisions."""
    READ = "read"
    WRITE = "write"
    ANALYTICS = "analytics"
    DDL = "ddl"
    TRANSACTION = "transaction"


class NodeRole(Enum):
    """Database node roles in the cluster."""
    MASTER = "master"
    REPLICA = "replica"
    ANALYTICS = "analytics"
    STANDBY = "standby"


class LoadBalancingStrategy(Enum):
    """Load balancing strategies for query distribution."""
    ROUND_ROBIN = "round_robin"
    LEAST_CONNECTIONS = "least_connections"
    WEIGHTED_RANDOM = "weighted_random"
    RESPONSE_TIME = "response_time"
    CONSISTENT_HASH = "consistent_hash"
    STICKY_SESSION = "sticky_session"


@dataclass
class DatabaseNode:
    """Represents a database node in the cluster."""
    node_id: str
    host: str
    port: int
    role: NodeRole
    weight: float = 1.0
    max_connections: int = 100
    current_connections: int = 0
    response_times: List[float] = field(default_factory=list)
    last_health_check: Optional[datetime] = None
    is_healthy: bool = True
    lag_bytes: int = 0  # For replicas
    capabilities: Set[str] = field(default_factory=set)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def get_avg_response_time(self, window_size: int = 10) -> float:
        """Get average response time over recent queries."""
        if not self.response_times:
            return 0.0
        recent = self.response_times[-window_size:]
        return sum(recent) / len(recent)
    
    def get_load_score(self) -> float:
        """Calculate load score for the node (lower is better)."""
        connection_ratio = self.current_connections / self.max_connections
        avg_response = self.get_avg_response_time()
        
        # Weight factors
        score = (connection_ratio * 0.4 + 
                min(avg_response / 1000, 1.0) * 0.3 +  # Normalize to 0-1
                (self.lag_bytes / 1_000_000) * 0.3)  # MB of lag
        
        # Apply weight inversely (higher weight = lower score = more preferred)
        return score / self.weight


@dataclass
class QueryRoutingDecision:
    """Represents a routing decision for a query."""
    selected_node: DatabaseNode
    query_type: QueryType
    strategy_used: LoadBalancingStrategy
    routing_reason: str
    alternative_nodes: List[DatabaseNode] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class QueryLoadBalancer:
    """Advanced query load balancer with intelligent routing."""
    
    def __init__(self):
        self.nodes: Dict[str, DatabaseNode] = {}
        self.node_groups: Dict[NodeRole, List[DatabaseNode]] = defaultdict(list)
        self.sticky_sessions: Dict[str, str] = {}  # session_id -> node_id
        self.query_cache: Dict[str, Tuple[str, datetime]] = {}  # query_hash -> (node_id, timestamp)
        self.round_robin_counters: Dict[NodeRole, int] = defaultdict(int)
        self.consistent_hash_ring: Dict[int, str] = {}
        self.query_patterns: Dict[str, QueryType] = {}
        self._health_check_task: Optional[asyncio.Task] = None
        self._stats_task: Optional[asyncio.Task] = None
        
        # Configuration
        self.default_strategy = LoadBalancingStrategy.LEAST_CONNECTIONS
        self.read_preference = NodeRole.REPLICA
        self.analytics_preference = NodeRole.ANALYTICS
        self.max_lag_bytes = 10_000_000  # 10MB max replication lag
        self.sticky_session_ttl = timedelta(minutes=5)
        self.query_cache_ttl = timedelta(seconds=60)
        
    async def initialize(self):
        """Initialize the load balancer."""
        logger.info("Initializing query load balancer")
        
        # Start background tasks
        self._health_check_task = asyncio.create_task(self._health_check_loop())
        self._stats_task = asyncio.create_task(self._stats_collection_loop())
        
        # Build consistent hash ring
        self._rebuild_hash_ring()
    
    def add_node(self, node: DatabaseNode):
        """Add a database node to the cluster."""
        self.nodes[node.node_id] = node
        self.node_groups[node.role].append(node)
        
        logger.info("Added database node",
                   node_id=node.node_id,
                   role=node.role.value,
                   host=node.host)
        
        # Rebuild hash ring when nodes change
        self._rebuild_hash_ring()
    
    def remove_node(self, node_id: str):
        """Remove a database node from the cluster."""
        if node_id in self.nodes:
            node = self.nodes[node_id]
            self.node_groups[node.role].remove(node)
            del self.nodes[node_id]
            
            # Clean up sticky sessions
            sessions_to_remove = [
                session_id for session_id, n_id in self.sticky_sessions.items()
                if n_id == node_id
            ]
            for session_id in sessions_to_remove:
                del self.sticky_sessions[session_id]
            
            logger.info("Removed database node", node_id=node_id)
            self._rebuild_hash_ring()
    
    async def route_query(
        self,
        query: str,
        session_id: Optional[str] = None,
        preferred_strategy: Optional[LoadBalancingStrategy] = None,
        constraints: Optional[Dict[str, Any]] = None
    ) -> QueryRoutingDecision:
        """Route a query to the appropriate database node."""
        
        # Analyze query type
        query_type = self._analyze_query_type(query)
        
        # Determine target node role
        target_role = self._determine_target_role(query_type, constraints)
        
        # Get available nodes
        available_nodes = self._get_available_nodes(target_role, constraints)
        
        if not available_nodes:
            # Fallback to master if no suitable nodes
            available_nodes = self._get_available_nodes(NodeRole.MASTER, constraints)
            if not available_nodes:
                raise RuntimeError("No available database nodes")
        
        # Select strategy
        strategy = preferred_strategy or self._select_strategy(query_type, session_id)
        
        # Route based on strategy
        selected_node = await self._route_by_strategy(
            strategy,
            available_nodes,
            query,
            session_id,
            target_role
        )
        
        # Update connection count
        selected_node.current_connections += 1
        
        # Build routing decision
        decision = QueryRoutingDecision(
            selected_node=selected_node,
            query_type=query_type,
            strategy_used=strategy,
            routing_reason=self._get_routing_reason(strategy, query_type, selected_node),
            alternative_nodes=available_nodes[:3] if len(available_nodes) > 1 else [],
            metadata={
                "target_role": target_role.value,
                "available_nodes": len(available_nodes),
                "session_id": session_id
            }
        )
        
        logger.info("Query routed",
                   node_id=selected_node.node_id,
                   query_type=query_type.value,
                   strategy=strategy.value)
        
        return decision
    
    def _analyze_query_type(self, query: str) -> QueryType:
        """Analyze query to determine its type."""
        # Parse query
        parsed = sqlparse.parse(query)[0] if sqlparse.parse(query) else None
        if not parsed:
            return QueryType.READ
        
        # Get first meaningful token
        first_token = None
        for token in parsed.tokens:
            if not token.is_whitespace:
                first_token = str(token).upper()
                break
        
        if not first_token:
            return QueryType.READ
        
        # Classify based on SQL command
        if first_token in ['SELECT', 'WITH']:
            # Check for analytics patterns
            query_upper = query.upper()
            if any(pattern in query_upper for pattern in [
                'GROUP BY', 'HAVING', 'WINDOW', 'PARTITION BY',
                'ROLLUP', 'CUBE', 'GROUPING SETS'
            ]):
                return QueryType.ANALYTICS
            return QueryType.READ
            
        elif first_token in ['INSERT', 'UPDATE', 'DELETE', 'MERGE']:
            return QueryType.WRITE
            
        elif first_token in ['CREATE', 'ALTER', 'DROP', 'TRUNCATE']:
            return QueryType.DDL
            
        elif first_token in ['BEGIN', 'START', 'COMMIT', 'ROLLBACK']:
            return QueryType.TRANSACTION
            
        else:
            return QueryType.READ
    
    def _determine_target_role(
        self,
        query_type: QueryType,
        constraints: Optional[Dict[str, Any]] = None
    ) -> NodeRole:
        """Determine target node role based on query type."""
        
        # Check constraints for explicit role
        if constraints and 'node_role' in constraints:
            return NodeRole(constraints['node_role'])
        
        # Route based on query type
        if query_type in [QueryType.WRITE, QueryType.DDL, QueryType.TRANSACTION]:
            return NodeRole.MASTER
        elif query_type == QueryType.ANALYTICS:
            # Prefer analytics nodes, fallback to replicas
            if self.node_groups[NodeRole.ANALYTICS]:
                return NodeRole.ANALYTICS
            return NodeRole.REPLICA
        else:  # READ queries
            # Prefer replicas for reads
            if self.node_groups[NodeRole.REPLICA]:
                return NodeRole.REPLICA
            return NodeRole.MASTER
    
    def _get_available_nodes(
        self,
        role: NodeRole,
        constraints: Optional[Dict[str, Any]] = None
    ) -> List[DatabaseNode]:
        """Get available nodes for a given role."""
        nodes = self.node_groups[role].copy()
        
        # Filter by health
        nodes = [n for n in nodes if n.is_healthy]
        
        # Apply constraints
        if constraints:
            # Filter by max lag
            if 'max_lag_bytes' in constraints:
                max_lag = constraints['max_lag_bytes']
                nodes = [n for n in nodes if n.lag_bytes <= max_lag]
            
            # Filter by capabilities
            if 'required_capabilities' in constraints:
                required = set(constraints['required_capabilities'])
                nodes = [n for n in nodes if required.issubset(n.capabilities)]
            
            # Filter by connection limit
            if 'max_connection_ratio' in constraints:
                max_ratio = constraints['max_connection_ratio']
                nodes = [
                    n for n in nodes
                    if n.current_connections / n.max_connections < max_ratio
                ]
        
        return nodes
    
    def _select_strategy(
        self,
        query_type: QueryType,
        session_id: Optional[str]
    ) -> LoadBalancingStrategy:
        """Select load balancing strategy based on context."""
        
        # Use sticky sessions if session exists
        if session_id and session_id in self.sticky_sessions:
            return LoadBalancingStrategy.STICKY_SESSION
        
        # Use consistent hashing for analytics queries (better cache locality)
        if query_type == QueryType.ANALYTICS:
            return LoadBalancingStrategy.CONSISTENT_HASH
        
        # Use response time for read queries
        if query_type == QueryType.READ:
            return LoadBalancingStrategy.RESPONSE_TIME
        
        # Default strategy
        return self.default_strategy
    
    async def _route_by_strategy(
        self,
        strategy: LoadBalancingStrategy,
        nodes: List[DatabaseNode],
        query: str,
        session_id: Optional[str],
        target_role: NodeRole
    ) -> DatabaseNode:
        """Route query based on selected strategy."""
        
        if strategy == LoadBalancingStrategy.ROUND_ROBIN:
            return self._round_robin_select(nodes, target_role)
            
        elif strategy == LoadBalancingStrategy.LEAST_CONNECTIONS:
            return self._least_connections_select(nodes)
            
        elif strategy == LoadBalancingStrategy.WEIGHTED_RANDOM:
            return self._weighted_random_select(nodes)
            
        elif strategy == LoadBalancingStrategy.RESPONSE_TIME:
            return self._response_time_select(nodes)
            
        elif strategy == LoadBalancingStrategy.CONSISTENT_HASH:
            return self._consistent_hash_select(nodes, query)
            
        elif strategy == LoadBalancingStrategy.STICKY_SESSION:
            return self._sticky_session_select(nodes, session_id)
            
        else:
            # Fallback to least connections
            return self._least_connections_select(nodes)
    
    def _round_robin_select(
        self,
        nodes: List[DatabaseNode],
        role: NodeRole
    ) -> DatabaseNode:
        """Select node using round-robin."""
        if not nodes:
            raise ValueError("No nodes available")
        
        counter = self.round_robin_counters[role]
        selected = nodes[counter % len(nodes)]
        self.round_robin_counters[role] = counter + 1
        
        return selected
    
    def _least_connections_select(self, nodes: List[DatabaseNode]) -> DatabaseNode:
        """Select node with least connections."""
        return min(nodes, key=lambda n: n.current_connections / n.max_connections)
    
    def _weighted_random_select(self, nodes: List[DatabaseNode]) -> DatabaseNode:
        """Select node using weighted random selection."""
        weights = [n.weight for n in nodes]
        return random.choices(nodes, weights=weights)[0]
    
    def _response_time_select(self, nodes: List[DatabaseNode]) -> DatabaseNode:
        """Select node with best response time."""
        return min(nodes, key=lambda n: n.get_avg_response_time())
    
    def _consistent_hash_select(
        self,
        nodes: List[DatabaseNode],
        query: str
    ) -> DatabaseNode:
        """Select node using consistent hashing."""
        # Hash the query
        query_hash = int(hashlib.md5(query.encode()).hexdigest(), 16)
        
        # Find closest node in hash ring
        ring_keys = sorted(self.consistent_hash_ring.keys())
        if not ring_keys:
            return nodes[0]
        
        # Binary search for closest key
        idx = 0
        for i, key in enumerate(ring_keys):
            if key >= query_hash:
                idx = i
                break
        
        node_id = self.consistent_hash_ring[ring_keys[idx]]
        
        # Find node in available nodes
        for node in nodes:
            if node.node_id == node_id:
                return node
        
        # Fallback if exact node not available
        return nodes[0]
    
    def _sticky_session_select(
        self,
        nodes: List[DatabaseNode],
        session_id: Optional[str]
    ) -> DatabaseNode:
        """Select node using sticky sessions."""
        if not session_id:
            return self._least_connections_select(nodes)
        
        # Check existing session
        if session_id in self.sticky_sessions:
            node_id = self.sticky_sessions[session_id]
            for node in nodes:
                if node.node_id == node_id:
                    return node
        
        # Create new sticky session
        selected = self._least_connections_select(nodes)
        self.sticky_sessions[session_id] = selected.node_id
        
        return selected
    
    def _rebuild_hash_ring(self):
        """Rebuild consistent hash ring."""
        self.consistent_hash_ring.clear()
        
        for node in self.nodes.values():
            # Add multiple points for better distribution
            for i in range(150):  # Virtual nodes
                key = f"{node.node_id}:{i}"
                hash_val = int(hashlib.md5(key.encode()).hexdigest(), 16)
                self.consistent_hash_ring[hash_val] = node.node_id
    
    def _get_routing_reason(
        self,
        strategy: LoadBalancingStrategy,
        query_type: QueryType,
        node: DatabaseNode
    ) -> str:
        """Get human-readable routing reason."""
        reasons = {
            LoadBalancingStrategy.ROUND_ROBIN: f"Round-robin selection for {query_type.value} query",
            LoadBalancingStrategy.LEAST_CONNECTIONS: f"Node has least connections ({node.current_connections}/{node.max_connections})",
            LoadBalancingStrategy.WEIGHTED_RANDOM: f"Weighted random selection (weight: {node.weight})",
            LoadBalancingStrategy.RESPONSE_TIME: f"Best response time ({node.get_avg_response_time():.2f}ms)",
            LoadBalancingStrategy.CONSISTENT_HASH: f"Consistent hash routing for query caching",
            LoadBalancingStrategy.STICKY_SESSION: f"Sticky session routing to maintain connection affinity"
        }
        return reasons.get(strategy, f"Routed using {strategy.value}")
    
    async def release_connection(self, node_id: str, response_time: Optional[float] = None):
        """Release a connection from a node."""
        if node_id in self.nodes:
            node = self.nodes[node_id]
            node.current_connections = max(0, node.current_connections - 1)
            
            # Record response time
            if response_time is not None:
                node.response_times.append(response_time)
                # Keep only recent times
                if len(node.response_times) > 100:
                    node.response_times = node.response_times[-100:]
    
    async def update_node_health(
        self,
        node_id: str,
        is_healthy: bool,
        lag_bytes: Optional[int] = None
    ):
        """Update node health status."""
        if node_id in self.nodes:
            node = self.nodes[node_id]
            node.is_healthy = is_healthy
            node.last_health_check = datetime.utcnow()
            
            if lag_bytes is not None:
                node.lag_bytes = lag_bytes
            
            logger.info("Node health updated",
                       node_id=node_id,
                       is_healthy=is_healthy,
                       lag_bytes=lag_bytes)
    
    async def _health_check_loop(self):
        """Background task for health checking."""
        while True:
            try:
                await asyncio.sleep(10)  # Check every 10 seconds
                
                for node in self.nodes.values():
                    # Check if health check is stale
                    if node.last_health_check:
                        age = datetime.utcnow() - node.last_health_check
                        if age > timedelta(seconds=30):
                            logger.warning("Node health check stale",
                                         node_id=node.node_id,
                                         age_seconds=age.total_seconds())
                            
                            # Mark unhealthy if too stale
                            if age > timedelta(minutes=1):
                                node.is_healthy = False
                
                # Clean up old sticky sessions
                now = datetime.utcnow()
                sessions_to_remove = []
                for session_id in list(self.sticky_sessions.keys()):
                    # Simple TTL check (would need to track timestamps properly)
                    sessions_to_remove.append(session_id)
                
                # Clean up old query cache
                cache_to_remove = [
                    k for k, (_, ts) in self.query_cache.items()
                    if now - ts > self.query_cache_ttl
                ]
                for k in cache_to_remove:
                    del self.query_cache[k]
                    
            except Exception as e:
                logger.error("Health check loop error", error=str(e))
    
    async def _stats_collection_loop(self):
        """Background task for statistics collection."""
        while True:
            try:
                await asyncio.sleep(60)  # Collect every minute
                
                stats = self.get_stats()
                logger.info("Load balancer statistics",
                           total_nodes=stats['total_nodes'],
                           healthy_nodes=stats['healthy_nodes'],
                           total_connections=stats['total_connections'])
                
            except Exception as e:
                logger.error("Stats collection error", error=str(e))
    
    def get_stats(self) -> Dict[str, Any]:
        """Get load balancer statistics."""
        total_connections = sum(n.current_connections for n in self.nodes.values())
        healthy_nodes = sum(1 for n in self.nodes.values() if n.is_healthy)
        
        role_stats = {}
        for role in NodeRole:
            nodes = self.node_groups[role]
            if nodes:
                role_stats[role.value] = {
                    'count': len(nodes),
                    'healthy': sum(1 for n in nodes if n.is_healthy),
                    'connections': sum(n.current_connections for n in nodes),
                    'avg_response_time': sum(n.get_avg_response_time() for n in nodes) / len(nodes)
                }
        
        return {
            'total_nodes': len(self.nodes),
            'healthy_nodes': healthy_nodes,
            'total_connections': total_connections,
            'sticky_sessions': len(self.sticky_sessions),
            'cached_queries': len(self.query_cache),
            'role_stats': role_stats,
            'strategies_available': [s.value for s in LoadBalancingStrategy]
        }
    
    async def shutdown(self):
        """Shutdown the load balancer."""
        logger.info("Shutting down query load balancer")
        
        # Cancel background tasks
        if self._health_check_task:
            self._health_check_task.cancel()
        if self._stats_task:
            self._stats_task.cancel()
        
        # Clear data structures
        self.nodes.clear()
        self.node_groups.clear()
        self.sticky_sessions.clear()
        self.query_cache.clear()
        self.consistent_hash_ring.clear()