import React, { useEffect, useState } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '../ui/card';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Badge } from '../ui/badge';
import { 
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '../ui/table';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '../ui/dialog';
import { Label } from '../ui/label';
import { Textarea } from '../ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';
import { Switch } from '../ui/switch';
import { 
  Plus, 
  Search, 
  Edit, 
  Trash2, 
  RefreshCw,
  Building2,
  Crown,
  Star,
  Zap,
  AlertCircle
} from 'lucide-react';
import { adminService, AdminTenant } from '../../services/admin';
import { format } from 'date-fns';
import { useLanguage } from '../../contexts/LanguageContext';
import { useTheme } from '../../contexts/ThemeContext';

interface CreateTenantForm {
  name: string;
  description: string;
  plan: string;
  settings: string;
  is_active: boolean;
}

export const TenantManagement: React.FC = () => {
  const { t } = useLanguage();
  const { resolvedTheme } = useTheme();
  const [tenants, setTenants] = useState<AdminTenant[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [isActiveFilter, setIsActiveFilter] = useState<string>('');
  const [currentPage, setCurrentPage] = useState(0);
  const [totalTenants, setTotalTenants] = useState(0);
  const [showCreateDialog, setShowCreateDialog] = useState(false);
  const [showEditDialog, setShowEditDialog] = useState(false);
  const [editingTenant, setEditingTenant] = useState<AdminTenant | null>(null);

  const [createForm, setCreateForm] = useState<CreateTenantForm>({
    name: '',
    description: '',
    plan: 'basic',
    settings: '',
    is_active: true
  });

  const [editForm, setEditForm] = useState<Partial<CreateTenantForm>>({});

  const limit = 20;

  useEffect(() => {
    loadTenants();
  }, [currentPage, searchTerm, isActiveFilter]);

  const loadTenants = async () => {
    try {
      setLoading(true);
      const params = new URLSearchParams({
        skip: (currentPage * limit).toString(),
        limit: limit.toString(),
      });

      if (searchTerm) params.append('search', searchTerm);
      if (isActiveFilter !== '') params.append('is_active', isActiveFilter);

      const response = await adminService.getTenants(params.toString());
      setTenants(response.items);
      setTotalTenants(response.total);
    } catch (error) {
      console.error('Error loading tenants:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateTenant = async () => {
    try {
      await adminService.createTenant(createForm);
      setShowCreateDialog(false);
      setCreateForm({
        name: '',
        description: '',
        plan: 'basic',
        settings: '',
        is_active: true
      });
      loadTenants();
    } catch (error) {
      console.error('Error creating tenant:', error);
    }
  };

  const handleEditTenant = async () => {
    if (!editingTenant) return;
    
    try {
      await adminService.updateTenant(editingTenant.id, editForm);
      setShowEditDialog(false);
      setEditingTenant(null);
      setEditForm({});
      loadTenants();
    } catch (error) {
      console.error('Error updating tenant:', error);
    }
  };

  const handleDeleteTenant = async (tenantId: string) => {
    if (!confirm('Are you sure you want to delete this organization? This will also remove all associated users and data.')) return;
    
    try {
      await adminService.deleteTenant(tenantId);
      loadTenants();
    } catch (error) {
      console.error('Error deleting tenant:', error);
    }
  };

  const openEditDialog = (tenant: AdminTenant) => {
    setEditingTenant(tenant);
    setEditForm({
      name: tenant.name,
      description: tenant.description || '',
      plan: tenant.plan,
      settings: tenant.settings || '',
      is_active: tenant.is_active
    });
    setShowEditDialog(true);
  };

  const getPlanBadgeVariant = (plan: string) => {
    switch (plan) {
      case 'enterprise': return 'destructive';
      case 'pro': return 'default';
      case 'basic': return 'outline';
      default: return 'outline';
    }
  };

  const getPlanIcon = (plan: string) => {
    switch (plan) {
      case 'enterprise': return <Crown className="h-3 w-3" />;
      case 'pro': return <Star className="h-3 w-3" />;
      case 'basic': return <Zap className="h-3 w-3" />;
      default: return null;
    }
  };

  return (
    <div className={`space-y-6 p-6 ${
      resolvedTheme === 'cosmic'
        ? 'bg-gradient-to-br from-black via-purple-900/20 to-cyan-900/20 min-h-screen'
        : resolvedTheme === 'dark'
        ? 'bg-gradient-to-br from-gray-900 via-gray-800 to-gray-900 min-h-screen'
        : 'bg-gradient-to-br from-slate-50 to-blue-50 min-h-screen'
    }`}>
      {/* Enhanced Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 bg-gradient-to-r from-green-500 to-emerald-600 rounded-xl flex items-center justify-center shadow-lg">
            <Building2 className="h-6 w-6 text-white" />
          </div>
          <div>
            <h2 className="text-2xl font-bold tracking-tight text-gray-900">Organization Management</h2>
            <p className="text-gray-600">
              Manage organizations and their subscription plans
            </p>
          </div>
        </div>
        <Dialog open={showCreateDialog} onOpenChange={setShowCreateDialog}>
          <DialogTrigger asChild>
            <Button className="flex items-center gap-2 shadow-lg">
              <Plus className="h-4 w-4" />
              Add Organization
            </Button>
          </DialogTrigger>
          <DialogContent className="sm:max-w-[500px]">
            <DialogHeader>
              <DialogTitle className="flex items-center gap-2">
                <Building2 className="h-5 w-5 text-green-600" />
                Create New Organization
              </DialogTitle>
              <DialogDescription>
                Add a new organization to the system.
              </DialogDescription>
            </DialogHeader>
            <div className="grid gap-6 py-4">
              <div className="grid grid-cols-4 items-center gap-4">
                <Label htmlFor="name" className="text-right font-medium">Name</Label>
                <Input
                  id="name"
                  className="col-span-3"
                  placeholder="Acme Corporation"
                  value={createForm.name}
                  onChange={(e) => setCreateForm({ ...createForm, name: e.target.value })}
                />
              </div>
              <div className="grid grid-cols-4 items-center gap-4">
                <Label htmlFor="description" className="text-right font-medium">Description</Label>
                <Textarea
                  id="description"
                  className="col-span-3"
                  rows={3}
                  placeholder="Brief description of the organization..."
                  value={createForm.description}
                  onChange={(e) => setCreateForm({ ...createForm, description: e.target.value })}
                />
              </div>
              <div className="grid grid-cols-4 items-center gap-4">
                <Label htmlFor="plan" className="text-right font-medium">Plan</Label>
                <Select value={createForm.plan} onValueChange={(value) => setCreateForm({ ...createForm, plan: value })}>
                  <SelectTrigger className="col-span-3">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="basic">Basic</SelectItem>
                    <SelectItem value="pro">Pro</SelectItem>
                    <SelectItem value="enterprise">Enterprise</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="grid grid-cols-4 items-center gap-4">
                <Label htmlFor="settings" className="text-right font-medium">Settings</Label>
                <Textarea
                  id="settings"
                  className="col-span-3"
                  rows={3}
                  placeholder='{"feature_flags": {"advanced_analytics": true}}'
                  value={createForm.settings}
                  onChange={(e) => setCreateForm({ ...createForm, settings: e.target.value })}
                />
              </div>
              <div className="grid grid-cols-4 items-center gap-4">
                <Label htmlFor="is_active" className="text-right font-medium">Active</Label>
                <div className="col-span-3">
                  <Switch
                    id="is_active"
                    checked={createForm.is_active}
                    onCheckedChange={(checked) => setCreateForm({ ...createForm, is_active: checked })}
                  />
                </div>
              </div>
            </div>
            <DialogFooter>
              <Button variant="outline" onClick={() => setShowCreateDialog(false)}>
                Cancel
              </Button>
              <Button type="submit" onClick={handleCreateTenant}>
                Create Organization
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </div>

      {/* Enhanced Filters */}
      <Card className="bg-white/90 backdrop-blur-sm shadow-lg border border-gray-200/50">
        <CardContent className="pt-6">
          <div className="flex items-center gap-4">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-3 h-4 w-4 text-gray-400" />
              <Input
                placeholder="Search organizations by name..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="pl-10"
              />
            </div>
            <Select value={isActiveFilter} onValueChange={setIsActiveFilter}>
              <SelectTrigger className="w-[180px]">
                <SelectValue placeholder="All organizations" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="">All organizations</SelectItem>
                <SelectItem value="true">Active only</SelectItem>
                <SelectItem value="false">Inactive only</SelectItem>
              </SelectContent>
            </Select>
            <Button variant="outline" size="sm" onClick={loadTenants} className="shadow-md">
              <RefreshCw className="h-4 w-4" />
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Enhanced Tenants Table */}
      <Card className="bg-white/90 backdrop-blur-sm shadow-xl border border-gray-200/50">
        <CardHeader className="bg-gradient-to-r from-green-50 to-emerald-50 border-b border-gray-200/50">
          <CardTitle className="flex items-center gap-3 text-xl">
            <Building2 className="h-6 w-6 text-green-600" />
            Organizations ({totalTenants})
          </CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          {loading ? (
            <div className="flex items-center justify-center h-64">
              <div className="text-center">
                <div className="w-12 h-12 border-4 border-green-200 border-t-green-600 rounded-full animate-spin mx-auto mb-4"></div>
                <p className="text-gray-600 font-medium">Loading organizations...</p>
              </div>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead className="font-semibold">ID</TableHead>
                  <TableHead className="font-semibold">Organization</TableHead>
                  <TableHead className="font-semibold">Plan</TableHead>
                  <TableHead className="font-semibold">Status</TableHead>
                  <TableHead className="font-semibold">Created</TableHead>
                  <TableHead className="font-semibold">Updated</TableHead>
                  <TableHead className="font-semibold text-center">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {tenants.map((tenant) => (
                  <TableRow key={tenant.id} className="hover:bg-green-50/50">
                    <TableCell>
                      <div className="font-mono text-xs text-gray-600">
                        {tenant.id}
                      </div>
                    </TableCell>
                    <TableCell>
                      <div className="flex items-center gap-3">
                        <div className="w-10 h-10 bg-gradient-to-r from-green-500 to-emerald-600 rounded-full flex items-center justify-center text-white font-semibold text-sm">
                          {tenant.name.charAt(0).toUpperCase()}
                        </div>
                        <div>
                          <div className="font-medium text-gray-900">{tenant.name}</div>
                          {tenant.description && (
                            <div className="text-sm text-gray-600 max-w-[200px] truncate">
                              {tenant.description}
                            </div>
                          )}
                        </div>
                      </div>
                    </TableCell>
                    <TableCell>
                      <Badge variant={getPlanBadgeVariant(tenant.plan)} className="flex items-center gap-1 w-fit">
                        {getPlanIcon(tenant.plan)}
                        {tenant.plan}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <Badge variant={tenant.is_active ? 'success' : 'secondary'} className="flex items-center gap-1 w-fit">
                        {tenant.is_active ? (
                          <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
                        ) : (
                          <AlertCircle className="h-3 w-3" />
                        )}
                        {tenant.is_active ? 'Active' : 'Inactive'}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <span className="text-sm text-gray-600">
                        {format(new Date(tenant.created_at), 'MMM dd, yyyy')}
                      </span>
                    </TableCell>
                    <TableCell>
                      <span className="text-sm text-gray-600">
                        {format(new Date(tenant.updated_at), 'MMM dd, yyyy')}
                      </span>
                    </TableCell>
                    <TableCell>
                      <div className="flex items-center justify-center gap-2">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => openEditDialog(tenant)}
                          className={`${
                            resolvedTheme === 'cosmic'
                              ? 'hover:bg-cyan-900/30 hover:text-cyan-300 text-cyan-400'
                              : resolvedTheme === 'dark'
                              ? 'hover:bg-gray-700 hover:text-white text-gray-300'
                              : 'hover:bg-green-100 hover:text-green-700 text-gray-600'
                          }`}
                        >
                          <Edit className="h-4 w-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleDeleteTenant(tenant.id)}
                          className={`${
                            resolvedTheme === 'cosmic'
                              ? 'hover:bg-red-900/30 hover:text-red-300 text-red-400'
                              : resolvedTheme === 'dark'
                              ? 'hover:bg-gray-700 hover:text-white text-gray-300'
                              : 'hover:bg-red-100 hover:text-red-700 text-gray-600'
                          }`}
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      {/* Edit Tenant Dialog */}
      <Dialog open={showEditDialog} onOpenChange={setShowEditDialog}>
        <DialogContent className="sm:max-w-[500px]">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Edit className="h-5 w-5 text-green-600" />
              Edit Organization
            </DialogTitle>
            <DialogDescription>
              Update organization information and settings.
            </DialogDescription>
          </DialogHeader>
          <div className="grid gap-6 py-4">
            <div className="grid grid-cols-4 items-center gap-4">
              <Label htmlFor="edit_name" className="text-right font-medium">Name</Label>
              <Input
                id="edit_name"
                className="col-span-3"
                value={editForm.name || ''}
                onChange={(e) => setEditForm({ ...editForm, name: e.target.value })}
              />
            </div>
            <div className="grid grid-cols-4 items-center gap-4">
              <Label htmlFor="edit_description" className="text-right font-medium">Description</Label>
              <Textarea
                id="edit_description"
                className="col-span-3"
                rows={3}
                value={editForm.description || ''}
                onChange={(e) => setEditForm({ ...editForm, description: e.target.value })}
              />
            </div>
            <div className="grid grid-cols-4 items-center gap-4">
              <Label htmlFor="edit_plan" className="text-right font-medium">Plan</Label>
              <Select value={editForm.plan || ''} onValueChange={(value) => setEditForm({ ...editForm, plan: value })}>
                <SelectTrigger className="col-span-3">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="basic">Basic</SelectItem>
                  <SelectItem value="pro">Pro</SelectItem>
                  <SelectItem value="enterprise">Enterprise</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="grid grid-cols-4 items-center gap-4">
              <Label htmlFor="edit_settings" className="text-right font-medium">Settings</Label>
              <Textarea
                id="edit_settings"
                className="col-span-3"
                rows={3}
                placeholder="JSON configuration (optional)"
                value={editForm.settings || ''}
                onChange={(e) => setEditForm({ ...editForm, settings: e.target.value })}
              />
            </div>
            <div className="grid grid-cols-4 items-center gap-4">
              <Label htmlFor="edit_is_active" className="text-right font-medium">Active</Label>
              <div className="col-span-3">
                <Switch
                  id="edit_is_active"
                  checked={editForm.is_active || false}
                  onCheckedChange={(checked) => setEditForm({ ...editForm, is_active: checked })}
                />
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowEditDialog(false)}>
              Cancel
            </Button>
            <Button type="submit" onClick={handleEditTenant}>
              Update Organization
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Enhanced Pagination */}
      {totalTenants > limit && (
        <Card className="bg-white/90 backdrop-blur-sm shadow-lg border border-gray-200/50">
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <p className="text-sm text-gray-600 font-medium">
                Showing {currentPage * limit + 1} to {Math.min((currentPage + 1) * limit, totalTenants)} of {totalTenants} organizations
              </p>
              <div className="flex items-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(Math.max(0, currentPage - 1))}
                  disabled={currentPage === 0}
                  className="shadow-md"
                >
                  Previous
                </Button>
                <div className="px-3 py-1 bg-green-100 text-green-800 rounded-lg text-sm font-medium">
                  Page {currentPage + 1}
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(currentPage + 1)}
                  disabled={(currentPage + 1) * limit >= totalTenants}
                  className="shadow-md"
                >
                  Next
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
};