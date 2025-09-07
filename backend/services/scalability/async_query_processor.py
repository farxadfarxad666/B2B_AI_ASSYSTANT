"""Asynchronous Query Processor with batch and streaming capabilities.

This module provides advanced async processing features including batch query
execution, result streaming, and pipeline processing for optimal performance.
"""

import asyncio
import json
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import (
    Dict, List, Optional, Any, AsyncIterator, 
    Callable, Tuple, Union, Set
)
from uuid import UUID, uuid4
import structlog
import aiofiles
from asyncio import Queue, QueueFull
import hashlib

logger = structlog.get_logger()


class ProcessingMode(Enum):
    """Query processing modes."""
    SINGLE = "single"
    BATCH = "batch"
    STREAM = "stream"
    PIPELINE = "pipeline"


class BatchStrategy(Enum):
    """Batch processing strategies."""
    TIME_BASED = "time_based"  # Batch by time window
    SIZE_BASED = "size_based"  # Batch by number of queries
    ADAPTIVE = "adaptive"  # Adapt based on load
    PRIORITY = "priority"  # Batch by priority groups


@dataclass
class QueryRequest:
    """Represents a query request."""
    request_id: str
    query: str
    database_id: str
    priority: int = 5  # 1-10, higher is more important
    timeout: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    callback: Optional[Callable] = None
    
    def __hash__(self):
        return hash(self.request_id)


@dataclass
class QueryResult:
    """Represents a query result."""
    request_id: str
    success: bool
    data: Optional[Any] = None
    error: Optional[str] = None
    execution_time: float = 0.0
    row_count: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class BatchConfig:
    """Configuration for batch processing."""
    max_batch_size: int = 100
    max_wait_time: float = 1.0  # seconds
    min_batch_size: int = 10
    priority_groups: List[Tuple[int, int]] = field(default_factory=lambda: [(8, 10), (5, 7), (1, 4)])
    adaptive_threshold: float = 0.8  # CPU threshold for adaptive batching


@dataclass
class StreamConfig:
    """Configuration for streaming."""
    chunk_size: int = 1000
    buffer_size: int = 10000
    backpressure_threshold: float = 0.9
    enable_compression: bool = True
    checkpoint_interval: int = 5000


class QueryBatch:
    """Represents a batch of queries."""
    
    def __init__(self, batch_id: str, strategy: BatchStrategy):
        self.batch_id = batch_id
        self.strategy = strategy
        self.queries: List[QueryRequest] = []
        self.created_at = datetime.utcnow()
        self.started_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None
        self.results: Dict[str, QueryResult] = {}
        
    def add_query(self, query: QueryRequest):
        """Add a query to the batch."""
        self.queries.append(query)
    
    def is_ready(self, config: BatchConfig) -> bool:
        """Check if batch is ready for execution."""
        if self.strategy == BatchStrategy.SIZE_BASED:
            return len(self.queries) >= config.max_batch_size
        elif self.strategy == BatchStrategy.TIME_BASED:
            age = (datetime.utcnow() - self.created_at).total_seconds()
            return (len(self.queries) >= config.min_batch_size and 
                   age >= config.max_wait_time)
        return False
    
    def get_priority(self) -> float:
        """Get average priority of batch."""
        if not self.queries:
            return 0
        return sum(q.priority for q in self.queries) / len(self.queries)


class AsyncQueryProcessor:
    """Advanced async query processor with batch and streaming support."""
    
    def __init__(
        self,
        batch_config: Optional[BatchConfig] = None,
        stream_config: Optional[StreamConfig] = None
    ):
        self.batch_config = batch_config or BatchConfig()
        self.stream_config = stream_config or StreamConfig()
        
        # Query queues
        self.pending_queue: Queue[QueryRequest] = Queue(maxsize=10000)
        self.priority_queues: Dict[int, Queue[QueryRequest]] = {}
        self._init_priority_queues()
        
        # Batch management
        self.active_batches: Dict[str, QueryBatch] = {}
        self.batch_results: Dict[str, List[QueryResult]] = {}
        
        # Stream management  
        self.active_streams: Dict[str, 'QueryStream'] = {}
        self.stream_buffers: Dict[str, Queue] = {}
        
        # Pipeline management
        self.pipelines: Dict[str, 'QueryPipeline'] = {}
        
        # Statistics
        self.stats = {
            'total_queries': 0,
            'completed_queries': 0,
            'failed_queries': 0,
            'total_batches': 0,
            'active_streams': 0,
            'avg_batch_size': 0,
            'avg_execution_time': 0
        }
        
        # Background tasks
        self._batch_processor_task: Optional[asyncio.Task] = None
        self._stream_processor_task: Optional[asyncio.Task] = None
        self._stats_task: Optional[asyncio.Task] = None
        
        # Execution function (to be injected)
        self.execute_query_fn: Optional[Callable] = None
        
    def _init_priority_queues(self):
        """Initialize priority-based queues."""
        for min_p, max_p in self.batch_config.priority_groups:
            for p in range(min_p, max_p + 1):
                self.priority_queues[p] = Queue(maxsize=1000)
    
    async def initialize(self, execute_fn: Callable):
        """Initialize the processor."""
        self.execute_query_fn = execute_fn
        
        # Start background tasks
        self._batch_processor_task = asyncio.create_task(self._batch_processor_loop())
        self._stream_processor_task = asyncio.create_task(self._stream_processor_loop())
        self._stats_task = asyncio.create_task(self._stats_collection_loop())
        
        logger.info("Async query processor initialized")
    
    async def submit_query(
        self,
        query: str,
        database_id: str,
        mode: ProcessingMode = ProcessingMode.SINGLE,
        priority: int = 5,
        timeout: Optional[float] = None,
        callback: Optional[Callable] = None
    ) -> Union[str, QueryResult]:
        """Submit a query for processing."""
        
        request_id = str(uuid4())
        request = QueryRequest(
            request_id=request_id,
            query=query,
            database_id=database_id,
            priority=priority,
            timeout=timeout,
            callback=callback
        )
        
        self.stats['total_queries'] += 1
        
        if mode == ProcessingMode.SINGLE:
            # Execute immediately
            return await self._execute_single(request)
            
        elif mode == ProcessingMode.BATCH:
            # Add to batch queue
            await self._add_to_batch(request)
            return request_id
            
        elif mode == ProcessingMode.STREAM:
            # Create stream
            stream = await self._create_stream(request)
            return stream.stream_id
            
        elif mode == ProcessingMode.PIPELINE:
            # Add to pipeline
            pipeline = await self._get_or_create_pipeline(database_id)
            await pipeline.add_query(request)
            return request_id
    
    async def _execute_single(self, request: QueryRequest) -> QueryResult:
        """Execute a single query immediately."""
        start_time = datetime.utcnow()
        
        try:
            if not self.execute_query_fn:
                raise RuntimeError("Execute function not set")
            
            # Execute with timeout
            if request.timeout:
                result_data = await asyncio.wait_for(
                    self.execute_query_fn(request.query, request.database_id),
                    timeout=request.timeout
                )
            else:
                result_data = await self.execute_query_fn(request.query, request.database_id)
            
            execution_time = (datetime.utcnow() - start_time).total_seconds()
            
            result = QueryResult(
                request_id=request.request_id,
                success=True,
                data=result_data,
                execution_time=execution_time,
                row_count=len(result_data) if isinstance(result_data, list) else 1
            )
            
            self.stats['completed_queries'] += 1
            
            # Call callback if provided
            if request.callback:
                await request.callback(result)
            
            return result
            
        except asyncio.TimeoutError:
            self.stats['failed_queries'] += 1
            return QueryResult(
                request_id=request.request_id,
                success=False,
                error="Query timeout"
            )
            
        except Exception as e:
            self.stats['failed_queries'] += 1
            logger.error("Query execution failed",
                        request_id=request.request_id,
                        error=str(e))
            
            return QueryResult(
                request_id=request.request_id,
                success=False,
                error=str(e)
            )
    
    async def _add_to_batch(self, request: QueryRequest):
        """Add query to appropriate batch."""
        # Find or create batch for priority group
        batch = self._get_or_create_batch(request.priority)
        batch.add_query(request)
        
        # Check if batch is ready
        if batch.is_ready(self.batch_config):
            await self._execute_batch(batch)
    
    def _get_or_create_batch(self, priority: int) -> QueryBatch:
        """Get existing batch or create new one for priority."""
        # Find priority group
        strategy = BatchStrategy.PRIORITY
        
        for batch in self.active_batches.values():
            if batch.strategy == strategy:
                # Check if batch accepts this priority
                avg_priority = batch.get_priority()
                if abs(avg_priority - priority) <= 2:  # Within range
                    if len(batch.queries) < self.batch_config.max_batch_size:
                        return batch
        
        # Create new batch
        batch_id = str(uuid4())
        batch = QueryBatch(batch_id, strategy)
        self.active_batches[batch_id] = batch
        self.stats['total_batches'] += 1
        
        return batch
    
    async def _execute_batch(self, batch: QueryBatch):
        """Execute a batch of queries."""
        batch.started_at = datetime.utcnow()
        
        logger.info("Executing batch",
                   batch_id=batch.batch_id,
                   size=len(batch.queries))
        
        # Group queries by database
        db_groups = defaultdict(list)
        for query in batch.queries:
            db_groups[query.database_id].append(query)
        
        # Execute in parallel per database
        tasks = []
        for db_id, queries in db_groups.items():
            # Combine queries if possible
            if self._can_combine_queries(queries):
                combined_query = self._combine_queries(queries)
                task = self._execute_combined(combined_query, db_id, queries)
            else:
                # Execute individually in parallel
                for query in queries:
                    task = self._execute_single(query)
                    tasks.append(task)
        
        # Wait for all to complete
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Store results
        for i, query in enumerate(batch.queries):
            if i < len(results):
                if isinstance(results[i], QueryResult):
                    batch.results[query.request_id] = results[i]
                else:
                    batch.results[query.request_id] = QueryResult(
                        request_id=query.request_id,
                        success=False,
                        error=str(results[i])
                    )
        
        batch.completed_at = datetime.utcnow()
        
        # Update stats
        execution_time = (batch.completed_at - batch.started_at).total_seconds()
        self.stats['avg_batch_size'] = (
            (self.stats['avg_batch_size'] * (self.stats['total_batches'] - 1) + 
             len(batch.queries)) / self.stats['total_batches']
        )
        
        # Clean up
        del self.active_batches[batch.batch_id]
        
        # Notify callbacks
        for query in batch.queries:
            if query.callback:
                result = batch.results.get(query.request_id)
                if result:
                    await query.callback(result)
    
    def _can_combine_queries(self, queries: List[QueryRequest]) -> bool:
        """Check if queries can be combined into a single execution."""
        if len(queries) < 2:
            return False
        
        # Check if all are SELECT queries on same table
        first_query = queries[0].query.strip().upper()
        if not first_query.startswith('SELECT'):
            return False
        
        # Simple check - can be enhanced
        base_table = self._extract_table_name(queries[0].query)
        if not base_table:
            return False
        
        for query in queries[1:]:
            if self._extract_table_name(query.query) != base_table:
                return False
        
        return True
    
    def _extract_table_name(self, query: str) -> Optional[str]:
        """Extract main table name from query."""
        # Simple extraction - can be enhanced with proper SQL parsing
        query_upper = query.upper()
        from_idx = query_upper.find('FROM')
        if from_idx == -1:
            return None
        
        # Get next word after FROM
        parts = query_upper[from_idx + 4:].strip().split()
        if parts:
            return parts[0].strip(',')
        return None
    
    def _combine_queries(self, queries: List[QueryRequest]) -> str:
        """Combine multiple queries into one."""
        # Simple UNION ALL combination - can be enhanced
        combined_parts = []
        for query in queries:
            combined_parts.append(f"({query.query})")
        
        return " UNION ALL ".join(combined_parts)
    
    async def _execute_combined(
        self,
        combined_query: str,
        database_id: str,
        original_queries: List[QueryRequest]
    ) -> List[QueryResult]:
        """Execute combined query and split results."""
        try:
            result_data = await self.execute_query_fn(combined_query, database_id)
            
            # Split results (simplified - would need proper logic)
            results = []
            for query in original_queries:
                results.append(QueryResult(
                    request_id=query.request_id,
                    success=True,
                    data=result_data,  # Would need to split properly
                    execution_time=0.0
                ))
            
            return results
            
        except Exception as e:
            # Return errors for all queries
            return [
                QueryResult(
                    request_id=q.request_id,
                    success=False,
                    error=str(e)
                ) for q in original_queries
            ]
    
    async def _create_stream(self, request: QueryRequest) -> 'QueryStream':
        """Create a streaming query execution."""
        stream = QueryStream(
            stream_id=str(uuid4()),
            request=request,
            config=self.stream_config
        )
        
        self.active_streams[stream.stream_id] = stream
        self.stats['active_streams'] += 1
        
        # Start streaming
        asyncio.create_task(self._stream_query(stream))
        
        return stream
    
    async def _stream_query(self, stream: 'QueryStream'):
        """Execute query with streaming results."""
        try:
            # Execute query with streaming
            async for chunk in self._execute_streaming(
                stream.request.query,
                stream.request.database_id,
                stream.config.chunk_size
            ):
                await stream.add_chunk(chunk)
                
                # Check backpressure
                if stream.get_buffer_usage() > stream.config.backpressure_threshold:
                    await asyncio.sleep(0.1)  # Slow down
            
            await stream.complete()
            
        except Exception as e:
            await stream.error(str(e))
        finally:
            self.stats['active_streams'] -= 1
            del self.active_streams[stream.stream_id]
    
    async def _execute_streaming(
        self,
        query: str,
        database_id: str,
        chunk_size: int
    ) -> AsyncIterator[List[Dict]]:
        """Execute query and yield results in chunks."""
        # This would integrate with actual database streaming
        # Simplified implementation
        
        result = await self.execute_query_fn(query, database_id)
        
        if isinstance(result, list):
            for i in range(0, len(result), chunk_size):
                chunk = result[i:i + chunk_size]
                yield chunk
    
    async def get_stream(self, stream_id: str) -> Optional['QueryStream']:
        """Get active stream by ID."""
        return self.active_streams.get(stream_id)
    
    async def read_stream(
        self,
        stream_id: str,
        max_items: Optional[int] = None
    ) -> AsyncIterator[Dict]:
        """Read from a stream."""
        stream = self.active_streams.get(stream_id)
        if not stream:
            raise ValueError(f"Stream {stream_id} not found")
        
        count = 0
        async for item in stream.read():
            yield item
            count += 1
            if max_items and count >= max_items:
                break
    
    def _get_or_create_pipeline(self, database_id: str) -> 'QueryPipeline':
        """Get or create pipeline for database."""
        if database_id not in self.pipelines:
            self.pipelines[database_id] = QueryPipeline(
                pipeline_id=str(uuid4()),
                database_id=database_id
            )
        return self.pipelines[database_id]
    
    async def _batch_processor_loop(self):
        """Background task for batch processing."""
        while True:
            try:
                await asyncio.sleep(self.batch_config.max_wait_time)
                
                # Check for ready batches
                for batch in list(self.active_batches.values()):
                    if batch.is_ready(self.batch_config):
                        await self._execute_batch(batch)
                    elif len(batch.queries) >= self.batch_config.min_batch_size:
                        # Check age
                        age = (datetime.utcnow() - batch.created_at).total_seconds()
                        if age >= self.batch_config.max_wait_time:
                            await self._execute_batch(batch)
                
            except Exception as e:
                logger.error("Batch processor error", error=str(e))
    
    async def _stream_processor_loop(self):
        """Background task for stream processing."""
        while True:
            try:
                await asyncio.sleep(1)
                
                # Monitor stream health
                for stream in list(self.active_streams.values()):
                    if stream.is_stale():
                        logger.warning("Stale stream detected",
                                     stream_id=stream.stream_id)
                        await stream.error("Stream timeout")
                        del self.active_streams[stream.stream_id]
                
            except Exception as e:
                logger.error("Stream processor error", error=str(e))
    
    async def _stats_collection_loop(self):
        """Background task for statistics collection."""
        while True:
            try:
                await asyncio.sleep(60)
                
                logger.info("Query processor statistics",
                           **self.stats)
                
            except Exception as e:
                logger.error("Stats collection error", error=str(e))
    
    def get_stats(self) -> Dict[str, Any]:
        """Get processor statistics."""
        return {
            **self.stats,
            'active_batches': len(self.active_batches),
            'pending_queries': self.pending_queue.qsize(),
            'pipeline_count': len(self.pipelines)
        }
    
    async def wait_for_result(
        self,
        request_id: str,
        timeout: float = 30.0
    ) -> Optional[QueryResult]:
        """Wait for a query result."""
        start_time = datetime.utcnow()
        
        while (datetime.utcnow() - start_time).total_seconds() < timeout:
            # Check batch results
            for batch in self.active_batches.values():
                if request_id in batch.results:
                    return batch.results[request_id]
            
            await asyncio.sleep(0.1)
        
        return None
    
    async def shutdown(self):
        """Shutdown the processor."""
        logger.info("Shutting down async query processor")
        
        # Cancel background tasks
        if self._batch_processor_task:
            self._batch_processor_task.cancel()
        if self._stream_processor_task:
            self._stream_processor_task.cancel()
        if self._stats_task:
            self._stats_task.cancel()
        
        # Complete remaining batches
        for batch in self.active_batches.values():
            if batch.queries:
                await self._execute_batch(batch)
        
        # Close streams
        for stream in self.active_streams.values():
            await stream.close()


class QueryStream:
    """Represents a streaming query execution."""
    
    def __init__(self, stream_id: str, request: QueryRequest, config: StreamConfig):
        self.stream_id = stream_id
        self.request = request
        self.config = config
        self.buffer: Queue = Queue(maxsize=config.buffer_size)
        self.is_complete = False
        self.error_msg: Optional[str] = None
        self.total_items = 0
        self.checkpoint_data: Dict[str, Any] = {}
        self.created_at = datetime.utcnow()
        self.last_read = datetime.utcnow()
    
    async def add_chunk(self, chunk: List[Dict]):
        """Add a chunk of data to the stream."""
        for item in chunk:
            await self.buffer.put(item)
            self.total_items += 1
            
            # Checkpoint if needed
            if self.total_items % self.config.checkpoint_interval == 0:
                await self._checkpoint()
    
    async def read(self) -> AsyncIterator[Dict]:
        """Read items from the stream."""
        while not self.is_complete or not self.buffer.empty():
            try:
                item = await asyncio.wait_for(self.buffer.get(), timeout=1.0)
                self.last_read = datetime.utcnow()
                yield item
            except asyncio.TimeoutError:
                if self.is_complete:
                    break
                continue
    
    async def complete(self):
        """Mark stream as complete."""
        self.is_complete = True
    
    async def error(self, error_msg: str):
        """Mark stream as errored."""
        self.error_msg = error_msg
        self.is_complete = True
    
    async def close(self):
        """Close the stream."""
        self.is_complete = True
        # Clear buffer
        while not self.buffer.empty():
            try:
                self.buffer.get_nowait()
            except:
                break
    
    def get_buffer_usage(self) -> float:
        """Get buffer usage percentage."""
        return self.buffer.qsize() / self.config.buffer_size
    
    def is_stale(self, timeout_seconds: float = 300) -> bool:
        """Check if stream is stale."""
        age = (datetime.utcnow() - self.last_read).total_seconds()
        return age > timeout_seconds
    
    async def _checkpoint(self):
        """Create a checkpoint for recovery."""
        self.checkpoint_data = {
            'stream_id': self.stream_id,
            'total_items': self.total_items,
            'timestamp': datetime.utcnow().isoformat()
        }


class QueryPipeline:
    """Represents a query processing pipeline."""
    
    def __init__(self, pipeline_id: str, database_id: str):
        self.pipeline_id = pipeline_id
        self.database_id = database_id
        self.stages: List[Callable] = []
        self.queue: Queue[QueryRequest] = Queue()
        self.results: Dict[str, QueryResult] = {}
        self.is_running = False
    
    def add_stage(self, stage_fn: Callable):
        """Add a processing stage to the pipeline."""
        self.stages.append(stage_fn)
    
    async def add_query(self, request: QueryRequest):
        """Add a query to the pipeline."""
        await self.queue.put(request)
        
        # Start pipeline if not running
        if not self.is_running:
            asyncio.create_task(self._run_pipeline())
    
    async def _run_pipeline(self):
        """Run the pipeline processing."""
        self.is_running = True
        
        try:
            while not self.queue.empty():
                request = await self.queue.get()
                
                # Process through stages
                result = request
                for stage in self.stages:
                    result = await stage(result)
                
                # Store result
                if isinstance(result, QueryResult):
                    self.results[request.request_id] = result
                
        finally:
            self.is_running = False