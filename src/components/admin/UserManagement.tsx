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
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../ui/select';
import { Switch } from '../ui/switch';
import { 
  UserPlus, 
  Search, 
  Edit, 
  Trash2, 
  RefreshCw,
  Users,
  Calendar,
  Shield,
  AlertCircle
} from 'lucide-react';
import { adminService } from '../../services/admin';
import { format } from 'date-fns';
import { useAuth } from '../../contexts/AuthContext';
import { useLanguage } from '../../contexts/LanguageContext';
import { useTheme } from '../../contexts/ThemeContext';

interface User {
  id: string;
  email: string;
  full_name: string | null;
  role: string;
  is_active: boolean;
  tenant_id: string;
  tenant?: {
    id: string;
    name: string;
    is_active: boolean;
  };
  last_login: string | null;
  created_at: string;
  updated_at: string;
}

interface Tenant {
  id: string;
  name: string;
  is_active: boolean;
}

interface CreateUserForm {
  email: string;
  full_name: string;
  password: string;
  role: string;
  tenant_id: string;
  is_active: boolean;
}

interface EditUserForm {
  email?: string;
  full_name?: string;
  password?: string;
  role?: string;
  tenant_id?: string;
  is_active?: boolean;
}

export const UserManagement: React.FC = () => {
  const { user } = useAuth();
  const { t } = useLanguage();
  const { resolvedTheme } = useTheme();
  const isSuperAdmin = user?.role === 'super_admin';
  
  const [users, setUsers] = useState<User[]>([]);
  const [tenants, setTenants] = useState<Tenant[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedTenant, setSelectedTenant] = useState<string>('');
  const [isActiveFilter, setIsActiveFilter] = useState<string>('');
  const [currentPage, setCurrentPage] = useState(0);
  const [totalUsers, setTotalUsers] = useState(0);
  const [showCreateDialog, setShowCreateDialog] = useState(false);
  const [showEditDialog, setShowEditDialog] = useState(false);
  const [editingUser, setEditingUser] = useState<User | null>(null);

  const [createForm, setCreateForm] = useState<CreateUserForm>({
    email: '',
    full_name: '',
    password: '',
    role: 'viewer',
    tenant_id: isSuperAdmin ? '' : (user?.tenant_id || ''),
    is_active: true
  });

  const [editForm, setEditForm] = useState<EditUserForm>({});

  const limit = 20;

  useEffect(() => {
    loadTenants();
  }, []);

  useEffect(() => {
    loadUsers();
  }, [currentPage, searchTerm, selectedTenant, isActiveFilter]);

  const loadUsers = async () => {
    try {
      setLoading(true);
      const params = new URLSearchParams({
        skip: (currentPage * limit).toString(),
        limit: limit.toString(),
      });

      if (searchTerm) params.append('search', searchTerm);
      if (selectedTenant) params.append('tenant_id', selectedTenant);
      if (isActiveFilter !== '') params.append('is_active', isActiveFilter);

      const response = await adminService.getUsers(params.toString());
      setUsers(response.items);
      setTotalUsers(response.total);
    } catch (error) {
      console.error('Error loading users:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadTenants = async () => {
    try {
      const response = await adminService.getTenants();
      setTenants(response.items);
    } catch (error) {
      console.error('Error loading tenants:', error);
    }
  };

  const handleCreateUser = async () => {
    try {
      // For regular admins, ensure tenant_id is set to their own
      const formData = {
        ...createForm,
        tenant_id: isSuperAdmin ? createForm.tenant_id : (user?.tenant_id || '')
      };
      await adminService.createUser(formData);
      setShowCreateDialog(false);
      setCreateForm({
        email: '',
        full_name: '',
        password: '',
        role: 'viewer',
        tenant_id: isSuperAdmin ? '' : (user?.tenant_id || ''),
        is_active: true
      });
      loadUsers();
    } catch (error) {
      console.error('Error creating user:', error);
    }
  };

  const handleEditUser = async () => {
    if (!editingUser) return;
    
    try {
      await adminService.updateUser(editingUser.id, editForm);
      setShowEditDialog(false);
      setEditingUser(null);
      setEditForm({});
      loadUsers();
    } catch (error) {
      console.error('Error updating user:', error);
    }
  };

  const handleDeleteUser = async (userId: string) => {
    if (!confirm('Are you sure you want to delete this user?')) return;
    
    try {
      await adminService.deleteUser(userId);
      loadUsers();
    } catch (error) {
      console.error('Error deleting user:', error);
    }
  };

  const openEditDialog = (user: User) => {
    setEditingUser(user);
    setEditForm({
      email: user.email,
      full_name: user.full_name || '',
      role: user.role,
      tenant_id: user.tenant_id,
      is_active: user.is_active
    });
    setShowEditDialog(true);
  };

  const getRoleBadgeVariant = (role: string) => {
    switch (role) {
      case 'super_admin': return 'destructive';
      case 'admin': return 'default';
      case 'analyst': return 'secondary';
      case 'viewer': return 'outline';
      default: return 'outline';
    }
  };

  const getRoleIcon = (role: string) => {
    switch (role) {
      case 'super_admin': return <Shield className="h-3 w-3" />;
      case 'admin': return <Shield className="h-3 w-3" />;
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
          <div className={`w-12 h-12 rounded-xl flex items-center justify-center shadow-lg ${
            resolvedTheme === 'cosmic'
              ? 'bg-gradient-to-r from-cyan-500 to-purple-600 cosmic-glow'
              : resolvedTheme === 'dark'
              ? 'bg-gradient-to-r from-blue-500 to-purple-600'
              : 'bg-gradient-to-r from-blue-500 to-purple-600'
          }`}>
            <Users className="h-6 w-6 text-white" />
          </div>
          <div>
            <h2 className={`text-2xl font-bold tracking-tight ${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-200 cosmic-text-glow'
                : resolvedTheme === 'dark'
                ? 'text-gray-100'
                : 'text-gray-900'
            }`}>{t('users.title')}</h2>
            <p className={`font-medium ${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-300'
                : resolvedTheme === 'dark'
                ? 'text-gray-200'
                : 'text-gray-600'
            }`}>
              {t('users.subtitle')}
            </p>
          </div>
        </div>
        <Dialog open={showCreateDialog} onOpenChange={(open) => {
          setShowCreateDialog(open);
          if (open) {
            // Reset form when dialog opens
            setCreateForm({
              email: '',
              full_name: '',
              password: '',
              role: 'viewer',
              tenant_id: isSuperAdmin ? '' : (user?.tenant_id || ''),
              is_active: true
            });
          }
        }}>
          <DialogTrigger asChild>
            <Button className={`flex items-center gap-2 shadow-lg ${
              resolvedTheme === 'cosmic'
                ? 'cosmic-button cosmic-button-glow'
                : resolvedTheme === 'dark'
                ? 'bg-gradient-to-r from-gray-700 to-gray-600 text-gray-100 hover:from-gray-600 hover:to-gray-500 border border-gray-500'
                : 'bg-blue-600 hover:bg-blue-700 text-white'
            }`}>
              <UserPlus className="h-4 w-4" />
              {t('users.addUser')}
            </Button>
          </DialogTrigger>
          <DialogContent className={`sm:max-w-[500px] ${
            resolvedTheme === 'cosmic'
              ? 'bg-gray-900/95 border-cyan-500/30 cosmic-glow'
              : resolvedTheme === 'dark'
              ? 'bg-gray-900/95 border-gray-600'
              : 'bg-white'
          }`}>
            <DialogHeader>
              <DialogTitle className={`flex items-center gap-2 ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-200'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-100'
                  : 'text-gray-900'
              }`}>
                <UserPlus className={`h-5 w-5 ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-400'
                    : resolvedTheme === 'dark'
                    ? 'text-blue-400'
                    : 'text-blue-600'
                }`} />
                {t('users.createNewUser')}
              </DialogTitle>
              <DialogDescription className={`${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-300'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-300'
                  : 'text-gray-600'
              }`}>
                {t('users.createUserDescription')}
              </DialogDescription>
            </DialogHeader>
            <div className="grid gap-6 py-4">
              <div className="grid grid-cols-4 items-center gap-4">
                <Label htmlFor="email" className={`text-right font-medium ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-200'
                    : resolvedTheme === 'dark'
                    ? 'text-gray-200'
                    : 'text-gray-700'
                }`}>{t('users.email')}</Label>
                <Input
                  id="email"
                  type="email"
                  className={`col-span-3 ${
                    resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
                  }`}
                  placeholder="user@company.com"
                  value={createForm.email}
                  onChange={(e) => setCreateForm({ ...createForm, email: e.target.value })}
                />
              </div>
              <div className="grid grid-cols-4 items-center gap-4">
                <Label htmlFor="full_name" className={`text-right font-medium ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-200'
                    : resolvedTheme === 'dark'
                    ? 'text-gray-200'
                    : 'text-gray-700'
                }`}>{t('users.fullName')}</Label>
                <Input
                  id="full_name"
                  className={`col-span-3 ${
                    resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
                  }`}
                  placeholder="John Doe"
                  value={createForm.full_name}
                  onChange={(e) => setCreateForm({ ...createForm, full_name: e.target.value })}
                />
              </div>
              <div className="grid grid-cols-4 items-center gap-4">
                <Label htmlFor="password" className={`text-right font-medium ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-200'
                    : resolvedTheme === 'dark'
                    ? 'text-gray-200'
                    : 'text-gray-700'
                }`}>{t('users.password')}</Label>
                <Input
                  id="password"
                  type="password"
                  className={`col-span-3 ${
                    resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
                  }`}
                  placeholder="Secure password"
                  value={createForm.password}
                  onChange={(e) => setCreateForm({ ...createForm, password: e.target.value })}
                />
              </div>
              <div className="grid grid-cols-4 items-center gap-4">
                <Label htmlFor="role" className={`text-right font-medium ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-200'
                    : resolvedTheme === 'dark'
                    ? 'text-gray-200'
                    : 'text-gray-700'
                }`}>{t('users.role')}</Label>
                <Select value={createForm.role} onValueChange={(value) => setCreateForm({ ...createForm, role: value })}>
                  <SelectTrigger className={`col-span-3 ${
                    resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
                  }`}>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent className={`${
                    resolvedTheme === 'cosmic'
                      ? 'bg-gray-800 border-cyan-500/30'
                      : resolvedTheme === 'dark'
                      ? 'bg-gray-800 border-gray-600'
                      : 'bg-white border-gray-200'
                  }`}>
                    <SelectItem value="viewer">Viewer</SelectItem>
                    <SelectItem value="analyst">Analyst</SelectItem>
                    <SelectItem value="admin">Admin</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              {isSuperAdmin && (
                <div className="grid grid-cols-4 items-center gap-4">
                  <Label htmlFor="tenant" className={`text-right font-medium ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-200'
                      : 'text-gray-700'
                  }`}>{t('users.organization')}</Label>
                  <Select value={createForm.tenant_id} onValueChange={(value) => setCreateForm({ ...createForm, tenant_id: value })}>
                    <SelectTrigger className={`col-span-3 ${
                      resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
                    }`}>
                      <SelectValue placeholder="Select organization" />
                    </SelectTrigger>
                    <SelectContent className={`${
                      resolvedTheme === 'cosmic'
                        ? 'bg-gray-800 border-cyan-500/30'
                        : resolvedTheme === 'dark'
                        ? 'bg-gray-800 border-gray-600'
                        : 'bg-white border-gray-200'
                    }`}>
                      {tenants.map((tenant) => (
                        <SelectItem key={tenant.id} value={tenant.id}>
                          {tenant.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              )}
              <div className="grid grid-cols-4 items-center gap-4">
                <Label htmlFor="is_active" className={`text-right font-medium ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-200'
                    : resolvedTheme === 'dark'
                    ? 'text-gray-200'
                    : 'text-gray-700'
                }`}>{t('users.active')}</Label>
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
              <Button 
                variant="outline" 
                onClick={() => setShowCreateDialog(false)}
                className={`${
                  resolvedTheme === 'cosmic'
                    ? 'cosmic-button cosmic-button-glow border-cyan-500/30 text-cyan-200 hover:bg-cyan-900/30'
                    : resolvedTheme === 'dark'
                    ? 'border-gray-500 text-gray-300 hover:bg-gray-700/80 hover:border-gray-400 bg-gray-800/50'
                    : 'border-gray-300 text-gray-700 hover:bg-gray-100'
                }`}
              >
                {t('common.cancel')}
              </Button>
              <Button 
                type="submit" 
                onClick={handleCreateUser}
                className={`${
                  resolvedTheme === 'cosmic'
                    ? 'cosmic-button cosmic-button-glow bg-gradient-to-r from-cyan-500 to-purple-600 text-white hover:from-cyan-400 hover:to-purple-500'
                    : resolvedTheme === 'dark'
                    ? 'bg-gradient-to-r from-gray-700 to-gray-600 text-gray-100 hover:from-gray-600 hover:to-gray-500 border border-gray-500'
                    : 'bg-gradient-to-r from-blue-500 to-purple-600 text-white hover:from-blue-400 hover:to-purple-500'
                }`}
              >
                {t('users.createUser')}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </div>

      {/* Enhanced Filters */}
      <Card className={`backdrop-blur-sm shadow-lg ${
        resolvedTheme === 'cosmic'
          ? 'bg-black/30 border-cyan-500/30 cosmic-glow'
          : resolvedTheme === 'dark'
          ? 'bg-gray-900/90 border-gray-600 shadow-2xl'
          : 'bg-white/90 border-gray-200/50'
      }`}>
        <CardContent className="pt-6">
          <div className="flex items-center gap-4">
            <div className="relative flex-1">
              <Search className={`absolute left-3 top-3 h-4 w-4 ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-400'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-400'
                  : 'text-gray-400'
              }`} />
              <Input
                placeholder={t('users.searchPlaceholder')}
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className={`pl-10 ${
                  resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
                }`}
              />
            </div>
            {isSuperAdmin && (
              <Select value={selectedTenant} onValueChange={setSelectedTenant}>
                <SelectTrigger className="w-[200px]">
                  <SelectValue placeholder="All organizations" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="">All organizations</SelectItem>
                  {tenants.map((tenant) => (
                    <SelectItem key={tenant.id} value={tenant.id}>
                      {tenant.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            )}
            <Select value={isActiveFilter} onValueChange={setIsActiveFilter}>
              <SelectTrigger className="w-[150px]">
                <SelectValue placeholder="All users" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="">{t('users.allUsers')}</SelectItem>
                <SelectItem value="true">{t('users.activeOnly')}</SelectItem>
                <SelectItem value="false">{t('users.inactiveOnly')}</SelectItem>
              </SelectContent>
            </Select>
            <Button variant="outline" size="sm" onClick={loadUsers} className={`shadow-lg transition-all duration-200 ${
              resolvedTheme === 'cosmic'
                ? 'cosmic-button cosmic-button-glow border-cyan-500/50 text-cyan-200 hover:bg-cyan-900/40 hover:border-cyan-400/70'
                : resolvedTheme === 'dark'
                ? 'border-gray-500 text-gray-200 hover:bg-gray-700/80 hover:border-gray-400 bg-gray-800/50'
                : 'border-gray-400 text-gray-700 hover:bg-gray-100 hover:border-gray-500 bg-white'
            }`}>
              <RefreshCw className="h-4 w-4" />
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Enhanced Users Table */}
      <Card className={`backdrop-blur-sm shadow-xl ${
        resolvedTheme === 'cosmic'
          ? 'bg-black/30 border-cyan-500/30 cosmic-glow'
          : resolvedTheme === 'dark'
          ? 'bg-gray-900/90 border-gray-600 shadow-2xl'
          : 'bg-white/90 border-gray-200/50'
      }`}>
        <CardHeader className={`border-b ${
          resolvedTheme === 'cosmic'
            ? 'bg-gradient-to-r from-cyan-900/30 to-purple-900/30 border-cyan-500/30'
            : resolvedTheme === 'dark'
            ? 'bg-gradient-to-r from-blue-900/40 to-purple-900/40 border-gray-600'
            : 'bg-gradient-to-r from-blue-50 to-purple-50 border-gray-200/50'
        }`}>
          <CardTitle className={`flex items-center gap-3 text-xl font-bold ${
            resolvedTheme === 'cosmic'
              ? 'text-cyan-200 cosmic-text-glow'
              : resolvedTheme === 'dark'
              ? 'text-gray-100'
              : 'text-gray-900'
          }`}>
            <Users className={`h-6 w-6 ${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-400'
                : resolvedTheme === 'dark'
                ? 'text-blue-400'
                : 'text-blue-600'
            }`} />
            {t('users.users')} ({totalUsers})
          </CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          {loading ? (
            <div className="flex items-center justify-center h-64">
              <div className="text-center">
                <div className="w-12 h-12 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin mx-auto mb-4"></div>
                <p className={`font-medium ${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-200'
                    : resolvedTheme === 'dark'
                    ? 'text-gray-300'
                    : 'text-gray-600'
                }`}>{t('users.loadingUsers')}</p>
              </div>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow className={`${
                  resolvedTheme === 'cosmic'
                    ? 'bg-cyan-900/20 border-cyan-500/30'
                    : resolvedTheme === 'dark'
                    ? 'bg-gray-800/60 border-gray-600'
                    : 'bg-gray-50 border-gray-200'
                }`}>
                  <TableHead className={`font-bold text-sm ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-100'
                      : 'text-gray-700'
                  }`}>{t('users.user')}</TableHead>
                  <TableHead className={`font-bold text-sm ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-100'
                      : 'text-gray-700'
                  }`}>{t('users.role')}</TableHead>
                  <TableHead className={`font-bold text-sm ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-100'
                      : 'text-gray-700'
                  }`}>{t('users.organization')}</TableHead>
                  <TableHead className={`font-bold text-sm ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-100'
                      : 'text-gray-700'
                  }`}>{t('users.status')}</TableHead>
                  <TableHead className={`font-bold text-sm ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-100'
                      : 'text-gray-700'
                  }`}>{t('users.lastLogin')}</TableHead>
                  <TableHead className={`font-bold text-sm ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-100'
                      : 'text-gray-700'
                  }`}>{t('users.created')}</TableHead>
                  <TableHead className={`font-bold text-sm text-center ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-100'
                      : 'text-gray-700'
                  }`}>{t('users.actions')}</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {users.map((user) => (
                  <TableRow key={user.id} className={`${
                    resolvedTheme === 'cosmic'
                      ? 'cosmic-table-row hover:bg-cyan-900/20 border-cyan-500/20 bg-gray-800/30'
                      : resolvedTheme === 'dark'
                      ? 'hover:bg-gray-700/60 border-gray-600 bg-gray-800/50'
                      : 'hover:bg-blue-50/50 border-gray-200 bg-white'
                  }`}>
                    <TableCell>
                      <div className="flex items-center gap-3">
                        <div className={`w-10 h-10 rounded-full flex items-center justify-center text-white font-semibold text-sm ${
                          resolvedTheme === 'cosmic'
                            ? 'bg-gradient-to-r from-cyan-500 to-purple-600 cosmic-glow'
                            : resolvedTheme === 'dark'
                            ? 'bg-gradient-to-r from-blue-500 to-purple-600 shadow-lg'
                            : 'bg-gradient-to-r from-blue-500 to-purple-600'
                        }`}>
                          {user.full_name?.charAt(0) || user.email.charAt(0).toUpperCase()}
                        </div>
                        <div>
                          <div className={`font-semibold text-sm ${
                            resolvedTheme === 'cosmic'
                              ? 'text-cyan-100'
                              : resolvedTheme === 'dark'
                              ? 'text-white'
                              : 'text-gray-900'
                          }`}>{user.email}</div>
                          {user.full_name && (
                            <div className={`text-sm font-medium ${
                              resolvedTheme === 'cosmic'
                                ? 'text-cyan-200'
                                : resolvedTheme === 'dark'
                                ? 'text-gray-200'
                                : 'text-gray-600'
                            }`}>{user.full_name}</div>
                          )}
                        </div>
                      </div>
                    </TableCell>
                    <TableCell>
                      <Badge variant={getRoleBadgeVariant(user.role)} className="flex items-center gap-1 w-fit">
                        {getRoleIcon(user.role)}
                        {user.role}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      {user.tenant ? (
                        <div className="flex items-center gap-2">
                          <span className={`font-semibold text-sm ${
                            resolvedTheme === 'cosmic'
                              ? 'text-cyan-100'
                              : resolvedTheme === 'dark'
                              ? 'text-white'
                              : 'text-gray-900'
                          }`}>{user.tenant.name}</span>
                          {!user.tenant.is_active && (
                            <Badge variant="outline" className="text-xs">{t('users.inactive')}</Badge>
                          )}
                        </div>
                      ) : (
                        <span className={`${
                          resolvedTheme === 'cosmic'
                            ? 'text-cyan-300'
                            : resolvedTheme === 'dark'
                            ? 'text-gray-300'
                            : 'text-gray-400'
                        }`}>{t('users.noOrganization')}</span>
                      )}
                    </TableCell>
                    <TableCell>
                      <Badge variant={user.is_active ? 'success' : 'secondary'} className="flex items-center gap-1 w-fit">
                        {user.is_active ? (
                          <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
                        ) : (
                          <AlertCircle className="h-3 w-3" />
                        )}
                        {user.is_active ? 'Active' : 'Inactive'}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <div className="flex items-center gap-2">
                        <Calendar className={`h-4 w-4 ${
                          resolvedTheme === 'cosmic'
                            ? 'text-cyan-400'
                            : resolvedTheme === 'dark'
                            ? 'text-gray-400'
                            : 'text-gray-400'
                        }`} />
                        <span className={`text-sm font-medium ${
                          resolvedTheme === 'cosmic'
                            ? 'text-cyan-100'
                            : resolvedTheme === 'dark'
                            ? 'text-gray-100'
                            : 'text-gray-700'
                        }`}>
                          {user.last_login ? format(new Date(user.last_login), 'MMM dd, yyyy') : 'Never'}
                        </span>
                      </div>
                    </TableCell>
                    <TableCell>
                      <span className={`text-sm font-medium ${
                        resolvedTheme === 'cosmic'
                          ? 'text-cyan-100'
                          : resolvedTheme === 'dark'
                          ? 'text-gray-100'
                          : 'text-gray-600'
                      }`}>
                        {format(new Date(user.created_at), 'MMM dd, yyyy')}
                      </span>
                    </TableCell>
                    <TableCell>
                      <div className="flex items-center justify-center gap-2">
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => openEditDialog(user)}
                          className={`${
                            resolvedTheme === 'cosmic'
                              ? 'hover:bg-cyan-900/30 hover:text-cyan-300 text-cyan-400 cosmic-button-glow'
                              : resolvedTheme === 'dark'
                              ? 'hover:bg-gray-700 hover:text-white text-gray-200'
                              : 'hover:bg-blue-100 hover:text-blue-700 text-blue-600'
                          }`}
                        >
                          <Edit className="h-4 w-4" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleDeleteUser(user.id)}
                          className={`${
                            resolvedTheme === 'cosmic'
                              ? 'hover:bg-red-900/30 hover:text-red-300 text-red-400 cosmic-button-glow'
                              : resolvedTheme === 'dark'
                              ? 'hover:bg-gray-700 hover:text-white text-gray-200'
                              : 'hover:bg-red-100 hover:text-red-700 text-red-600'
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

      {/* Edit User Dialog */}
      <Dialog open={showEditDialog} onOpenChange={setShowEditDialog}>
        <DialogContent className={`sm:max-w-[500px] ${
          resolvedTheme === 'cosmic'
            ? 'bg-gray-900/95 border-cyan-500/30 cosmic-glow'
            : resolvedTheme === 'dark'
            ? 'bg-gray-900/95 border-gray-600'
            : 'bg-white'
        }`}>
          <DialogHeader>
            <DialogTitle className={`flex items-center gap-2 ${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-200'
                : resolvedTheme === 'dark'
                ? 'text-gray-100'
                : 'text-gray-900'
            }`}>
              <Edit className={`h-5 w-5 ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-400'
                  : resolvedTheme === 'dark'
                  ? 'text-blue-400'
                  : 'text-blue-600'
              }`} />
              {t('users.editUser')}
            </DialogTitle>
            <DialogDescription className={`${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-300'
                : resolvedTheme === 'dark'
                ? 'text-gray-300'
                : 'text-gray-600'
            }`}>
              {t('users.updateUserDescription')}
            </DialogDescription>
          </DialogHeader>
          <div className="grid gap-6 py-4">
            <div className="grid grid-cols-4 items-center gap-4">
              <Label htmlFor="edit_email" className={`text-right font-medium ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-200'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-200'
                  : 'text-gray-700'
              }`}>{t('users.email')}</Label>
              <Input
                id="edit_email"
                type="email"
                className={`col-span-3 ${
                  resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
                }`}
                value={editForm.email || ''}
                onChange={(e) => setEditForm({ ...editForm, email: e.target.value })}
              />
            </div>
            <div className="grid grid-cols-4 items-center gap-4">
              <Label htmlFor="edit_full_name" className={`text-right font-medium ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-200'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-200'
                  : 'text-gray-700'
              }`}>{t('users.fullName')}</Label>
              <Input
                id="edit_full_name"
                className={`col-span-3 ${
                  resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
                }`}
                value={editForm.full_name || ''}
                onChange={(e) => setEditForm({ ...editForm, full_name: e.target.value })}
              />
            </div>
            <div className="grid grid-cols-4 items-center gap-4">
              <Label htmlFor="edit_password" className={`text-right font-medium ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-200'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-200'
                  : 'text-gray-700'
              }`}>{t('users.password')}</Label>
              <Input
                id="edit_password"
                type="password"
                className={`col-span-3 ${
                  resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
                }`}
                placeholder={t('users.leaveBlankToKeepCurrent')}
                value={editForm.password || ''}
                onChange={(e) => setEditForm({ ...editForm, password: e.target.value })}
              />
            </div>
            <div className="grid grid-cols-4 items-center gap-4">
              <Label htmlFor="edit_role" className={`text-right font-medium ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-200'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-200'
                  : 'text-gray-700'
              }`}>{t('users.role')}</Label>
              <Select value={editForm.role || ''} onValueChange={(value) => setEditForm({ ...editForm, role: value })}>
                <SelectTrigger className={`col-span-3 ${
                  resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
                }`}>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent className={`${
                  resolvedTheme === 'cosmic'
                    ? 'bg-gray-800 border-cyan-500/30'
                    : resolvedTheme === 'dark'
                    ? 'bg-gray-800 border-gray-600'
                    : 'bg-white border-gray-200'
                }`}>
                  <SelectItem value="user">{t('roles.user')}</SelectItem>
                  <SelectItem value="analyst">{t('roles.analyst')}</SelectItem>
                  <SelectItem value="admin">{t('roles.admin')}</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="grid grid-cols-4 items-center gap-4">
              <Label htmlFor="edit_tenant" className={`text-right font-medium ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-200'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-200'
                  : 'text-gray-700'
              }`}>{t('users.organization')}</Label>
              <div className="col-span-3">
                <Input
                  id="edit_tenant"
                  value={tenants.find(t => t.id === editForm.tenant_id)?.name || t('users.noOrganization')}
                  disabled
                  className={`${
                    resolvedTheme === 'cosmic'
                      ? 'bg-gray-800/50 border-cyan-500/30 text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'bg-gray-800/50 border-gray-600 text-gray-300'
                      : 'bg-gray-50'
                  }`}
                />
              </div>
            </div>
            <div className="grid grid-cols-4 items-center gap-4">
              <Label htmlFor="edit_is_active" className={`text-right font-medium ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-200'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-200'
                  : 'text-gray-700'
              }`}>{t('users.active')}</Label>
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
            <Button 
              variant="outline" 
              onClick={() => setShowEditDialog(false)}
              className={`${
                resolvedTheme === 'cosmic'
                  ? 'cosmic-button cosmic-button-glow border-cyan-500/30 text-cyan-200 hover:bg-cyan-900/30'
                  : resolvedTheme === 'dark'
                  ? 'border-gray-500 text-gray-300 hover:bg-gray-700/80 hover:border-gray-400 bg-gray-800/50'
                  : 'border-gray-300 text-gray-700 hover:bg-gray-100'
              }`}
            >
              {t('common.cancel')}
            </Button>
            <Button 
              type="submit" 
              onClick={handleEditUser}
              className={`${
                resolvedTheme === 'cosmic'
                  ? 'cosmic-button cosmic-button-glow bg-gradient-to-r from-cyan-500 to-purple-600 text-white hover:from-cyan-400 hover:to-purple-500'
                  : resolvedTheme === 'dark'
                  ? 'bg-gradient-to-r from-gray-700 to-gray-600 text-gray-100 hover:from-gray-600 hover:to-gray-500 border border-gray-500'
                  : 'bg-gradient-to-r from-blue-500 to-purple-600 text-white hover:from-blue-400 hover:to-purple-500'
              }`}
            >
              {t('users.updateUser')}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Enhanced Pagination */}
      {totalUsers > limit && (
        <Card className={`backdrop-blur-sm shadow-lg ${
          resolvedTheme === 'cosmic'
            ? 'bg-black/30 border-cyan-500/30 cosmic-glow'
            : resolvedTheme === 'dark'
            ? 'bg-gray-900/90 border-gray-600 shadow-2xl'
            : 'bg-white/90 border-gray-200/50'
        }`}>
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <p className={`text-sm font-semibold ${
                resolvedTheme === 'cosmic'
                  ? 'text-cyan-100'
                  : resolvedTheme === 'dark'
                  ? 'text-gray-100'
                  : 'text-gray-600'
              }`}>
                {t('common.showing')} {currentPage * limit + 1} {t('activities.to')} {Math.min((currentPage + 1) * limit, totalUsers)} {t('activities.of')} {totalUsers} {t('users.users').toLowerCase()}
              </p>
              <div className="flex items-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(Math.max(0, currentPage - 1))}
                  disabled={currentPage === 0}
                  className={`shadow-md ${
                    resolvedTheme === 'cosmic'
                      ? 'cosmic-button cosmic-button-glow border-cyan-500/30 text-cyan-300 hover:bg-cyan-900/30 disabled:opacity-50'
                      : resolvedTheme === 'dark'
                      ? 'border-gray-600 text-gray-300 hover:bg-gray-700 disabled:opacity-50'
                      : 'border-gray-300 text-gray-700 hover:bg-gray-100 disabled:opacity-50'
                  }`}
                >
                  {t('common.previous')}
                </Button>
                <div className={`px-3 py-1 rounded-lg text-sm font-medium ${
                  resolvedTheme === 'cosmic'
                    ? 'bg-cyan-900/50 text-cyan-300 border border-cyan-500/30'
                    : resolvedTheme === 'dark'
                    ? 'bg-blue-900/50 text-blue-300'
                    : 'bg-blue-100 text-blue-800'
                }`}>
                  {t('common.page')} {currentPage + 1}
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(currentPage + 1)}
                  disabled={(currentPage + 1) * limit >= totalUsers}
                  className={`shadow-md ${
                    resolvedTheme === 'cosmic'
                      ? 'cosmic-button cosmic-button-glow border-cyan-500/30 text-cyan-300 hover:bg-cyan-900/30 disabled:opacity-50'
                      : resolvedTheme === 'dark'
                      ? 'border-gray-600 text-gray-300 hover:bg-gray-700 disabled:opacity-50'
                      : 'border-gray-300 text-gray-700 hover:bg-gray-100 disabled:opacity-50'
                  }`}
                >
                  {t('common.next')}
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
};