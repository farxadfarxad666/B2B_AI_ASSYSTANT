import React, { useState, useEffect } from 'react';
import { 
  Cog6ToothIcon, 
  ShieldCheckIcon, 
  BoltIcon,
  CpuChipIcon,
  CircleStackIcon,
  LockClosedIcon,
  ServerStackIcon,
  PuzzlePieceIcon,
  BellIcon,
  PaintBrushIcon,
  ArrowPathIcon,
  CheckIcon,
  ExclamationTriangleIcon
} from '@heroicons/react/24/outline';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Switch } from '@/components/ui/switch';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { 
  Select, 
  SelectContent, 
  SelectItem, 
  SelectTrigger, 
  SelectValue 
} from '@/components/ui/select';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import { toast } from 'sonner';
import { cn } from '@/lib/utils';
import settingsService from '@/services/settingsService';
import { useAuth } from '@/contexts/AuthContext';
import { useLanguage } from '@/contexts/LanguageContext';
import { useTheme } from '@/contexts/ThemeContext';
import { Loader2 } from 'lucide-react';

interface SettingCategory {
  id: string;
  name: string;
  icon: React.ElementType;
  description: string;
  color: string;
}

const categories: SettingCategory[] = [
  { 
    id: 'general', 
    name: 'general', 
    icon: Cog6ToothIcon, 
    description: 'General application settings',
    color: 'from-gray-500 to-gray-600'
  },
  { 
    id: 'security', 
    name: 'security', 
    icon: ShieldCheckIcon, 
    description: 'Security and authentication',
    color: 'from-red-500 to-rose-600'
  },
  { 
    id: 'performance', 
    name: 'performance', 
    icon: BoltIcon, 
    description: 'Performance optimization',
    color: 'from-yellow-500 to-orange-600'
  },
  { 
    id: 'ai_models', 
    name: 'ai_models', 
    icon: CpuChipIcon, 
    description: 'AI model configurations',
    color: 'from-purple-500 to-indigo-600'
  },
  { 
    id: 'query_execution', 
    name: 'query_execution', 
    icon: CircleStackIcon, 
    description: 'Query execution settings',
    color: 'from-blue-500 to-cyan-600'
  },
  { 
    id: 'data_governance', 
    name: 'data_governance', 
    icon: LockClosedIcon, 
    description: 'Data governance policies',
    color: 'from-emerald-500 to-green-600'
  },
  { 
    id: 'caching', 
    name: 'caching', 
    icon: ServerStackIcon, 
    description: 'Cache configuration',
    color: 'from-teal-500 to-cyan-600'
  },
  { 
    id: 'integrations', 
    name: 'integrations', 
    icon: PuzzlePieceIcon, 
    description: 'External integrations',
    color: 'from-pink-500 to-rose-600'
  },
  { 
    id: 'notifications', 
    name: 'notifications', 
    icon: BellIcon, 
    description: 'Notification preferences',
    color: 'from-indigo-500 to-purple-600'
  },
  { 
    id: 'appearance', 
    name: 'appearance', 
    icon: PaintBrushIcon, 
    description: 'UI/UX appearance',
    color: 'from-violet-500 to-purple-600'
  }
];

export default function Settings() {
  const { user } = useAuth();
  const { language, setLanguage, t } = useLanguage();
  const { theme, setTheme, resolvedTheme } = useTheme();
  const [selectedCategory, setSelectedCategory] = useState('general');
  const [settingsLevel, setSettingsLevel] = useState<'user' | 'tenant' | 'system'>('user');
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [settings, setSettings] = useState<any>({});
  const [originalSettings, setOriginalSettings] = useState<any>({});
  const [hasChanges, setHasChanges] = useState(false);

  // Check if user is admin or super admin
  const isAdmin = user?.role === 'admin' || user?.role === 'super_admin';
  const isSuperAdmin = user?.role === 'super_admin';

  useEffect(() => {
    loadSettings();
  }, [selectedCategory, settingsLevel]);

  useEffect(() => {
    // Check if settings have changed
    setHasChanges(JSON.stringify(settings) !== JSON.stringify(originalSettings));
  }, [settings, originalSettings]);

  const loadSettings = async () => {
    setLoading(true);
    try {
      const data = await settingsService.getSettings(settingsLevel, selectedCategory);
      // If loading general settings, ensure current language is set
      if (selectedCategory === 'general') {
        if (!data.language) {
          data.language = language;
        }
        // Set organization name from user's context if not already set
        if (!data.organization_name && user?.tenant_id) {
          // For now, use a placeholder. In a real app, this would come from the tenant info
          data.organization_name = `Organization ${user.tenant_id}`;
        } else if (!data.organization_name) {
          data.organization_name = 'My Organization';
        }
      }
      setSettings(data);
      setOriginalSettings(data);
    } catch (error) {
      console.error('Failed to load settings:', error);
      toast.error(t('settings.failedToLoad'));
      // Set default settings on error
      if (selectedCategory === 'general') {
        const defaultSettings = {
          organization_name: user?.tenant_id ? `Organization ${user.tenant_id}` : 'My Organization',
          language: language,
          timezone: 'UTC',
          currency: 'USD',
          date_format: 'YYYY-MM-DD',
          time_format: '24h',
          default_page_size: 50,
          session_timeout_minutes: 30,
          enable_telemetry: false,
          maintenance_mode: false
        };
        setSettings(defaultSettings);
        setOriginalSettings(defaultSettings);
      }
    } finally {
      setLoading(false);
    }
  };

  const saveSettings = async () => {
    setSaving(true);
    try {
      await settingsService.updateSettings(settingsLevel, selectedCategory, settings);
      setOriginalSettings(settings);
      setHasChanges(false);
      toast.success(t('settings.savedSuccessfully'));
    } catch (error) {
      console.error('Failed to save settings:', error);
      toast.error(t('settings.failedToSave'));
    } finally {
      setSaving(false);
    }
  };

  const resetToDefaults = async () => {
    if (confirm(t('settings.confirmReset'))) {
      try {
        await settingsService.resetToDefaults(settingsLevel, selectedCategory);
        await loadSettings();
        toast.success(t('settings.resetSuccess'));
      } catch (error) {
        console.error('Failed to reset settings:', error);
        toast.error(t('settings.failedToReset'));
      }
    }
  };

  const handleSettingChange = (key: string, value: any) => {
    setSettings((prev: any) => ({
      ...prev,
      [key]: value
    }));
    
    // Update language context when language setting changes
    if (key === 'language') {
      setLanguage(value);
    }
    
    // Update theme context when theme setting changes
    if (key === 'theme') {
      setTheme(value);
    }
  };

  const renderGeneralSettings = () => (
    <div className="space-y-6">
      {/* Section Header */}
      <div className="mb-6">
        <h2 className={cn(
          "text-2xl font-bold mb-2",
          resolvedTheme === 'cosmic' ? "cosmic-text" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
        )}>
          {t('settings.generalTitle')}
        </h2>
        <p className={cn(
          "text-sm",
          resolvedTheme === 'cosmic' ? "text-cyan-200" : "text-muted-foreground"
        )}>
          {t('settings.generalDescription')}
        </p>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="space-y-2">
          <Label htmlFor="organization_name">{t('settings.organization_name')}</Label>
          <Input
            id="organization_name"
            value={settings.organization_name || ''}
            onChange={(e) => handleSettingChange('organization_name', e.target.value)}
            placeholder={t('settings.enterOrganizationName')}
            disabled={!isSuperAdmin}
            className={`${
              !isSuperAdmin ? 'bg-gray-50' : ''
            } ${
              resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
            } ${
              resolvedTheme === 'dark' ? 'bg-gray-800 border-gray-600 text-gray-200' : ''
            }`}
          />
          {!isSuperAdmin && (
            <p className="text-xs text-muted-foreground">
              {t('settings.organizationNameHelp')}
            </p>
          )}
        </div>

        <div className="space-y-2">
          <Label htmlFor="timezone">{t('settings.timezone')}</Label>
          <Select
            value={settings.timezone || 'UTC'}
            onValueChange={(value) => handleSettingChange('timezone', value)}
          >
            <SelectTrigger className={`${
              resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
            } ${
              resolvedTheme === 'dark' ? 'bg-gray-800 border-gray-600 text-gray-200' : ''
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
              <SelectItem value="UTC">{t('settings.timezone.utc')}</SelectItem>
              <SelectItem value="America/New_York">{t('settings.timezone.eastern')}</SelectItem>
              <SelectItem value="America/Chicago">{t('settings.timezone.central')}</SelectItem>
              <SelectItem value="America/Denver">{t('settings.timezone.mountain')}</SelectItem>
              <SelectItem value="America/Los_Angeles">{t('settings.timezone.pacific')}</SelectItem>
              <SelectItem value="Europe/London">{t('settings.timezone.london')}</SelectItem>
              <SelectItem value="Europe/Paris">{t('settings.timezone.paris')}</SelectItem>
              <SelectItem value="Europe/Moscow">{t('settings.timezone.moscow')}</SelectItem>
              <SelectItem value="Asia/Baku">{t('settings.timezone.baku')}</SelectItem>
              <SelectItem value="Asia/Dubai">{t('settings.timezone.dubai')}</SelectItem>
              <SelectItem value="Asia/Istanbul">{t('settings.timezone.istanbul')}</SelectItem>
              <SelectItem value="Asia/Tokyo">{t('settings.timezone.tokyo')}</SelectItem>
              <SelectItem value="Asia/Shanghai">{t('settings.timezone.shanghai')}</SelectItem>
              <SelectItem value="Asia/Singapore">{t('settings.timezone.singapore')}</SelectItem>
              <SelectItem value="Australia/Sydney">{t('settings.timezone.sydney')}</SelectItem>
            </SelectContent>
          </Select>
        </div>

        <div className="space-y-2">
          <Label htmlFor="language">{t('settings.language')}</Label>
          <Select
            value={settings.language || 'en'}
            onValueChange={(value) => handleSettingChange('language', value)}
          >
            <SelectTrigger className={`${
              resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
            } ${
              resolvedTheme === 'dark' ? 'bg-gray-800 border-gray-600 text-gray-200' : ''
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
              <SelectItem value="en">🇬🇧 {t('settings.language.english')}</SelectItem>
              <SelectItem value="ru">🇷🇺 {t('settings.language.russian')}</SelectItem>
              <SelectItem value="az">🇦🇿 {t('settings.language.azerbaijani')}</SelectItem>
            </SelectContent>
          </Select>
          <p className="text-xs text-muted-foreground">
            {t('settings.languageHelp')}
          </p>
        </div>

        <div className="space-y-2">
          <Label htmlFor="date_format">{t('settings.date_format')}</Label>
          <Select
            value={settings.date_format || 'YYYY-MM-DD'}
            onValueChange={(value) => handleSettingChange('date_format', value)}
          >
            <SelectTrigger>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="YYYY-MM-DD">YYYY-MM-DD</SelectItem>
              <SelectItem value="MM/DD/YYYY">MM/DD/YYYY</SelectItem>
              <SelectItem value="DD/MM/YYYY">DD/MM/YYYY</SelectItem>
              <SelectItem value="DD.MM.YYYY">DD.MM.YYYY</SelectItem>
            </SelectContent>
          </Select>
        </div>

        <div className="space-y-2">
          <Label htmlFor="time_format">{t('settings.time_format')}</Label>
          <Select
            value={settings.time_format || '24h'}
            onValueChange={(value) => handleSettingChange('time_format', value)}
          >
            <SelectTrigger>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="24h">{t('settings.timeFormat.24h')}</SelectItem>
              <SelectItem value="12h">{t('settings.timeFormat.12h')}</SelectItem>
            </SelectContent>
          </Select>
        </div>

        <div className="space-y-2">
          <Label htmlFor="default_page_size">{t('settings.defaultPageSize')}</Label>
          <Input
            id="default_page_size"
            type="number"
            value={settings.default_page_size || 50}
            onChange={(e) => handleSettingChange('default_page_size', parseInt(e.target.value))}
            min="10"
            max="200"
            className={`${
              resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
            } ${
              resolvedTheme === 'dark' ? 'bg-gray-800 border-gray-600 text-gray-200' : ''
            }`}
          />
        </div>

        <div className="space-y-2">
          <Label htmlFor="session_timeout_minutes">{t('settings.sessionTimeout')}</Label>
          <Input
            id="session_timeout_minutes"
            type="number"
            value={settings.session_timeout_minutes || 30}
            onChange={(e) => handleSettingChange('session_timeout_minutes', parseInt(e.target.value))}
            min="5"
            max="1440"
            className={`${
              resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
            } ${
              resolvedTheme === 'dark' ? 'bg-gray-800 border-gray-600 text-gray-200' : ''
            }`}
          />
        </div>
      </div>

      <Separator />

      <div className="space-y-4">
        <h3 className="text-lg font-semibold">{t('settings.featureToggles')}</h3>
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <div className="space-y-0.5">
              <Label>{t('settings.enableTelemetry')}</Label>
              <p className="text-sm text-muted-foreground">
                {t('settings.telemetryDescription')}
              </p>
            </div>
            <Switch
              checked={settings.enable_telemetry || false}
              onCheckedChange={(checked) => handleSettingChange('enable_telemetry', checked)}
            />
          </div>

          <div className="flex items-center justify-between">
            <div className="space-y-0.5">
              <Label>{t('settings.maintenanceMode')}</Label>
              <p className="text-sm text-muted-foreground">
                {t('settings.maintenanceModeDescription')}
              </p>
            </div>
            <Switch
              checked={settings.maintenance_mode || false}
              onCheckedChange={(checked) => handleSettingChange('maintenance_mode', checked)}
              disabled={!isAdmin}
            />
          </div>
        </div>
      </div>
    </div>
  );

  const renderSecuritySettings = () => (
    <div className="space-y-6">
      {/* Section Header */}
      <div className="mb-6">
        <h2 className={cn(
          "text-2xl font-bold mb-2",
          resolvedTheme === 'cosmic' ? "cosmic-text" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
        )}>
          {t('settings.securityTitle')}
        </h2>
        <p className={cn(
          "text-sm",
          resolvedTheme === 'cosmic' ? "text-cyan-200" : "text-muted-foreground"
        )}>
          {t('settings.securityDescription')}
        </p>
      </div>
      
      <div className="space-y-4">
        <h3 className={cn(
          "text-lg font-semibold",
          resolvedTheme === 'cosmic' ? "text-cyan-300" : resolvedTheme === 'dark' ? "text-gray-200" : "text-gray-800"
        )}>{t('settings.authentication')}</h3>
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <div className="space-y-0.5">
              <Label>{t('settings.enforceMFA')}</Label>
              <p className="text-sm text-muted-foreground">
                {t('settings.mfaDescription')}
              </p>
            </div>
            <Switch
              checked={settings.enforce_mfa || false}
              onCheckedChange={(checked) => handleSettingChange('enforce_mfa', checked)}
            />
          </div>

          <div className="flex items-center justify-between">
            <div className="space-y-0.5">
              <Label>{t('settings.ssoEnabled')}</Label>
              <p className="text-sm text-muted-foreground">
                {t('settings.ssoDescription')}
              </p>
            </div>
            <Switch
              checked={settings.enable_sso || false}
              onCheckedChange={(checked) => handleSettingChange('enable_sso', checked)}
            />
          </div>
        </div>
      </div>

      <Separator />

      <div className="space-y-4">
        <h3 className="text-lg font-semibold">{t('settings.passwordPolicy')}</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="space-y-2">
            <Label htmlFor="password_min_length">{t('settings.passwordMinLength')}</Label>
            <Input
              id="password_min_length"
              type="number"
              value={settings.password_min_length || 8}
              onChange={(e) => handleSettingChange('password_min_length', parseInt(e.target.value))}
              min="6"
              max="32"
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="password_expiry_days">{t('settings.passwordExpiryDays')}</Label>
            <Input
              id="password_expiry_days"
              type="number"
              value={settings.password_expiry_days || 90}
              onChange={(e) => handleSettingChange('password_expiry_days', parseInt(e.target.value))}
              min="0"
              max="365"
            />
          </div>

          <div className="flex items-center space-x-2">
            <Switch
              id="password_require_uppercase"
              checked={settings.password_require_uppercase || false}
              onCheckedChange={(checked) => handleSettingChange('password_require_uppercase', checked)}
            />
            <Label htmlFor="password_require_uppercase">{t('settings.requireUppercase')}</Label>
          </div>

          <div className="flex items-center space-x-2">
            <Switch
              id="password_require_lowercase"
              checked={settings.password_require_lowercase || false}
              onCheckedChange={(checked) => handleSettingChange('password_require_lowercase', checked)}
            />
            <Label htmlFor="password_require_lowercase">{t('settings.requireLowercase')}</Label>
          </div>

          <div className="flex items-center space-x-2">
            <Switch
              id="password_require_numbers"
              checked={settings.password_require_numbers || false}
              onCheckedChange={(checked) => handleSettingChange('password_require_numbers', checked)}
            />
            <Label htmlFor="password_require_numbers">{t('settings.requireNumbers')}</Label>
          </div>

          <div className="flex items-center space-x-2">
            <Switch
              id="password_require_special"
              checked={settings.password_require_special || false}
              onCheckedChange={(checked) => handleSettingChange('password_require_special', checked)}
            />
            <Label htmlFor="password_require_special">{t('settings.requireSpecialChars')}</Label>
          </div>
        </div>
      </div>

      <Separator />

      <div className="space-y-4">
        <h3 className="text-lg font-semibold">{t('settings.securityFeatures')}</h3>
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <div className="space-y-0.5">
              <Label>{t('settings.dataEncryptionAtRest')}</Label>
              <p className="text-sm text-muted-foreground">
                {t('settings.dataEncryptionDescription')}
              </p>
            </div>
            <Switch
              checked={settings.data_encryption_at_rest || false}
              onCheckedChange={(checked) => handleSettingChange('data_encryption_at_rest', checked)}
            />
          </div>

          <div className="flex items-center justify-between">
            <div className="space-y-0.5">
              <Label>{t('settings.enforceSSL')}</Label>
              <p className="text-sm text-muted-foreground">
                {t('settings.enforceSSLDescription')}
              </p>
            </div>
            <Switch
              checked={settings.enforce_ssl || false}
              onCheckedChange={(checked) => handleSettingChange('enforce_ssl', checked)}
            />
          </div>
        </div>
      </div>
    </div>
  );

  const renderAISettings = () => (
    <div className="space-y-6">
      {/* Section Header */}
      <div className="mb-6">
        <h2 className={cn(
          "text-2xl font-bold mb-2",
          resolvedTheme === 'cosmic' ? "cosmic-text" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
        )}>
          {t('settings.aiModelsTitle')}
        </h2>
        <p className={cn(
          "text-sm",
          resolvedTheme === 'cosmic' ? "text-cyan-200" : "text-muted-foreground"
        )}>
          {t('settings.aiModelsDescription')}
        </p>
      </div>
      <div className="space-y-4">
        <h3 className="text-lg font-semibold">{t('settings.modelConfiguration')}</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="space-y-2">
            <Label htmlFor="default_llm_provider" className={`${
              resolvedTheme === 'cosmic'
                ? 'text-cyan-300'
                : resolvedTheme === 'dark'
                ? 'text-gray-300'
                : 'text-gray-700'
            }`}>{t('settings.defaultLLMProvider')}</Label>
            <Select
              value={settings.default_llm_provider || 'openai'}
              onValueChange={(value) => handleSettingChange('default_llm_provider', value)}
            >
              <SelectTrigger className={`${
                resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
              } ${
                resolvedTheme === 'dark' ? 'bg-gray-800 border-gray-600 text-gray-200' : ''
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
                <SelectItem value="openai">OpenAI</SelectItem>
                <SelectItem value="anthropic">Anthropic</SelectItem>
                <SelectItem value="google">Google</SelectItem>
                <SelectItem value="azure">Azure OpenAI</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div className="space-y-2">
            <Label htmlFor="openai_model">{t('settings.openAIModel')}</Label>
            <Select
              value={settings.openai_model || 'gpt-4-turbo-preview'}
              onValueChange={(value) => handleSettingChange('openai_model', value)}
            >
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="gpt-4-turbo-preview">GPT-4 Turbo</SelectItem>
                <SelectItem value="gpt-4">GPT-4</SelectItem>
                <SelectItem value="gpt-3.5-turbo">GPT-3.5 Turbo</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div className="space-y-2">
            <Label htmlFor="temperature">{t('settings.temperature')}</Label>
            <div className="flex items-center space-x-2">
              <Input
                id="temperature"
                type="number"
                value={settings.temperature || 0.7}
                onChange={(e) => handleSettingChange('temperature', parseFloat(e.target.value))}
                min="0"
                max="2"
                step="0.1"
                className={`flex-1 ${
                  resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
                } ${
                  resolvedTheme === 'dark' ? 'bg-gray-800 border-gray-600 text-gray-200' : ''
                }`}
              />
              <span className="text-sm text-muted-foreground">{settings.temperature || 0.7}</span>
            </div>
          </div>

          <div className="space-y-2">
            <Label htmlFor="max_tokens">{t('settings.maxTokens')}</Label>
            <Input
              id="max_tokens"
              type="number"
              value={settings.max_tokens || 4096}
              onChange={(e) => handleSettingChange('max_tokens', parseInt(e.target.value))}
              min="100"
              max="128000"
              className={`${
                resolvedTheme === 'cosmic' ? 'cosmic-input' : ''
              } ${
                resolvedTheme === 'dark' ? 'bg-gray-800 border-gray-600 text-gray-200' : ''
              }`}
            />
          </div>
        </div>
      </div>

      <Separator />

      <div className="space-y-4">
        <h3 className="text-lg font-semibold">{t('settings.aiFeatures')}</h3>
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <div className="space-y-0.5">
              <Label>{t('settings.contextLearning')}</Label>
              <p className="text-sm text-muted-foreground">
                {t('settings.contextLearningDescription')}
              </p>
            </div>
            <Switch
              checked={settings.enable_context_learning || false}
              onCheckedChange={(checked) => handleSettingChange('enable_context_learning', checked)}
            />
          </div>

          <div className="flex items-center justify-between">
            <div className="space-y-0.5">
              <Label>{t('settings.enableSemanticSearch')}</Label>
              <p className="text-sm text-muted-foreground">
                {t('settings.semanticSearchDescription')}
              </p>
            </div>
            <Switch
              checked={settings.enable_semantic_search || false}
              onCheckedChange={(checked) => handleSettingChange('enable_semantic_search', checked)}
            />
          </div>

          <div className="flex items-center justify-between">
            <div className="space-y-0.5">
              <Label>{t('settings.enableRAG')}</Label>
              <p className="text-sm text-muted-foreground">
                {t('settings.ragDescription')}
              </p>
            </div>
            <Switch
              checked={settings.enable_rag || false}
              onCheckedChange={(checked) => handleSettingChange('enable_rag', checked)}
            />
          </div>

          <div className="flex items-center justify-between">
            <div className="space-y-0.5">
              <Label>{t('settings.hallucinationDetection')}</Label>
              <p className="text-sm text-muted-foreground">
                {t('settings.hallucinationDetectionDescription')}
              </p>
            </div>
            <Switch
              checked={settings.hallucination_detection || false}
              onCheckedChange={(checked) => handleSettingChange('hallucination_detection', checked)}
            />
          </div>
        </div>
      </div>
    </div>
  );


  const renderAppearanceSettings = () => {
    return (
      <>
        <div className="space-y-6">
          {/* Section Header */}
          <div className="mb-6">
            <h2 className={cn(
              "text-2xl font-bold mb-2",
              resolvedTheme === 'cosmic' ? "cosmic-text" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
            )}>
              {t('settings.appearanceTitle')}
            </h2>
            <p className={cn(
              "text-sm",
              resolvedTheme === 'cosmic' ? "text-cyan-200" : "text-muted-foreground"
            )}>
              {t('settings.appearanceDescription')}
            </p>
          </div>
          <div className="space-y-4">
            <h3 className={`text-lg font-semibold ${
              resolvedTheme === 'cosmic'
                ? 'cosmic-text'
                : resolvedTheme === 'dark'
                ? 'text-white'
                : 'text-gray-900'
            }`}>Theme</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="theme" className={`${
                  resolvedTheme === 'cosmic'
                    ? 'text-cyan-300'
                    : resolvedTheme === 'dark'
                    ? 'text-gray-300'
                    : 'text-gray-700'
                }`}>Color Theme</Label>
                <Select
                  value={theme || 'light'}
                  onValueChange={(value) => handleSettingChange('theme', value)}
                >
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="light">🌞 Light</SelectItem>
                    <SelectItem value="dark">🌙 Dark</SelectItem>
                    <SelectItem value="cosmic">✨ Cosmic (Neon)</SelectItem>
                  </SelectContent>
                </Select>
                <p className="text-xs text-muted-foreground">
                  {resolvedTheme === 'cosmic' && 'Experience the cosmic neon theme with glowing effects and animations'}
                </p>
              </div>

              <div className="space-y-2">
                <Label htmlFor="primary_color">Primary Color</Label>
                <div className="flex items-center space-x-2">
                  <Input
                    id="primary_color"
                    type="color"
                    value={settings.primary_color || '#6366f1'}
                    onChange={(e) => handleSettingChange('primary_color', e.target.value)}
                    className="w-20 h-10"
                  />
                  <Input
                    value={settings.primary_color || '#6366f1'}
                    onChange={(e) => handleSettingChange('primary_color', e.target.value)}
                    placeholder="#6366f1"
                    className="flex-1"
                  />
                </div>
              </div>

              <div className="space-y-2">
                <Label htmlFor="font_family">Font Family</Label>
                <Select
                  value={settings.font_family || 'Inter'}
                  onValueChange={(value) => handleSettingChange('font_family', value)}
                >
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="Inter">Inter</SelectItem>
                    <SelectItem value="Roboto">Roboto</SelectItem>
                    <SelectItem value="Open Sans">Open Sans</SelectItem>
                    <SelectItem value="Lato">Lato</SelectItem>
                    <SelectItem value="System">System Default</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-2">
                <Label htmlFor="font_size">Font Size</Label>
                <Select
                  value={settings.font_size || '14px'}
                  onValueChange={(value) => handleSettingChange('font_size', value)}
                >
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="12px">Small (12px)</SelectItem>
                    <SelectItem value="14px">Medium (14px)</SelectItem>
                    <SelectItem value="16px">Large (16px)</SelectItem>
                    <SelectItem value="18px">Extra Large (18px)</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>
          </div>

          <Separator />

          {/* Theme Preview */}
          <div className="space-y-4">
            <h3 className={`text-lg font-semibold ${
              resolvedTheme === 'cosmic'
                ? 'cosmic-text'
                : resolvedTheme === 'dark'
                ? 'text-white'
                : 'text-gray-900'
            }`}>Theme Preview</h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div 
                className={cn(
                  "p-4 rounded-lg border-2 cursor-pointer transition-all",
                  theme === 'light' ? "border-blue-500 bg-blue-50" : resolvedTheme === 'dark' ? "border-gray-600 hover:border-gray-500 bg-gray-800" : "border-gray-200 hover:border-gray-300"
                )}
                onClick={() => handleSettingChange('theme', 'light')}
              >
                <div className="bg-white rounded p-3 mb-2">
                  <div className="h-2 bg-gray-200 rounded mb-1"></div>
                  <div className="h-2 bg-gray-200 rounded w-3/4 mb-1"></div>
                  <div className="h-2 bg-blue-500 rounded w-1/2"></div>
                </div>
                <p className={`text-sm font-medium ${
                  resolvedTheme === 'dark' ? 'text-white' : 'text-gray-900'
                }`}>Light Theme</p>
                <p className={`text-xs ${
                  resolvedTheme === 'dark' ? 'text-gray-400' : 'text-gray-500'
                }`}>Clean and bright</p>
              </div>

              <div 
                className={cn(
                  "p-4 rounded-lg border-2 cursor-pointer transition-all",
                  theme === 'dark' ? "border-blue-500 bg-blue-50" : resolvedTheme === 'dark' ? "border-gray-600 hover:border-gray-500 bg-gray-800" : "border-gray-200 hover:border-gray-300"
                )}
                onClick={() => handleSettingChange('theme', 'dark')}
              >
                <div className="bg-gray-900 rounded p-3 mb-2">
                  <div className="h-2 bg-gray-700 rounded mb-1"></div>
                  <div className="h-2 bg-gray-700 rounded w-3/4 mb-1"></div>
                  <div className="h-2 bg-blue-400 rounded w-1/2"></div>
                </div>
                <p className={`text-sm font-medium ${
                  resolvedTheme === 'dark' ? 'text-white' : 'text-gray-900'
                }`}>Dark Theme</p>
                <p className={`text-xs ${
                  resolvedTheme === 'dark' ? 'text-gray-400' : 'text-gray-500'
                }`}>Easy on the eyes</p>
              </div>

              <div 
                className={cn(
                  "p-4 rounded-lg border-2 cursor-pointer transition-all",
                  theme === 'cosmic' ? "border-cyan-500 bg-cyan-50" : resolvedTheme === 'dark' ? "border-gray-600 hover:border-gray-500 bg-gray-800" : "border-gray-200 hover:border-gray-300"
                )}
                onClick={() => handleSettingChange('theme', 'cosmic')}
              >
                <div className="bg-gradient-to-br from-purple-900 via-blue-900 to-indigo-900 rounded p-3 mb-2 relative overflow-hidden">
                  <div className="absolute inset-0 bg-gradient-to-r from-cyan-400/20 to-pink-400/20"></div>
                  <div className="relative">
                    <div className="h-2 bg-cyan-400/60 rounded mb-1"></div>
                    <div className="h-2 bg-pink-400/60 rounded w-3/4 mb-1"></div>
                    <div className="h-2 bg-gradient-to-r from-cyan-400 to-pink-400 rounded w-1/2"></div>
                  </div>
                </div>
                <p className={`text-sm font-medium ${
                  resolvedTheme === 'dark' ? 'text-white' : 'text-gray-900'
                }`}>Cosmic Theme</p>
                <p className={`text-xs ${
                  resolvedTheme === 'dark' ? 'text-gray-400' : 'text-gray-500'
                }`}>Neon and futuristic</p>
              </div>
            </div>
          </div>

          <Separator />

          <div className="space-y-4">
            <h3 className={`text-lg font-semibold ${
              resolvedTheme === 'cosmic'
                ? 'cosmic-text'
                : resolvedTheme === 'dark'
                ? 'text-white'
                : 'text-gray-900'
            }`}>UI Preferences</h3>
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label className={`${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-300'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-300'
                      : 'text-gray-700'
                  }`}>Compact Mode</Label>
                  <p className={`text-sm ${
                    resolvedTheme === 'cosmic'
                      ? 'text-cyan-200'
                      : resolvedTheme === 'dark'
                      ? 'text-gray-400'
                      : 'text-muted-foreground'
                  }`}>
                    Reduce spacing for more content density
                  </p>
                </div>
                <Switch
                  checked={settings.compact_mode || false}
                  onCheckedChange={(checked) => handleSettingChange('compact_mode', checked)}
                />
              </div>

              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label>Show Breadcrumbs</Label>
                  <p className="text-sm text-muted-foreground">
                    Display navigation breadcrumbs
                  </p>
                </div>
                <Switch
                  checked={settings.show_breadcrumbs || false}
                  onCheckedChange={(checked) => handleSettingChange('show_breadcrumbs', checked)}
                />
              </div>

              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label>Enable Animations</Label>
                  <p className="text-sm text-muted-foreground">
                    Enable UI animations and transitions
                  </p>
                </div>
                <Switch
                  checked={settings.animation_enabled || false}
                  onCheckedChange={(checked) => handleSettingChange('animation_enabled', checked)}
                />
              </div>

              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label>Keyboard Shortcuts</Label>
                  <p className="text-sm text-muted-foreground">
                    Enable keyboard shortcuts for navigation
                  </p>
                </div>
                <Switch
                  checked={settings.keyboard_shortcuts || false}
                  onCheckedChange={(checked) => handleSettingChange('keyboard_shortcuts', checked)}
                />
              </div>
            </div>
          </div>
        </div>
      </>
    );
  };

  const renderPerformanceSettings = () => (
    <div className="space-y-6">
      {/* Section Header */}
      <div className="mb-6">
        <h2 className={cn(
          "text-2xl font-bold mb-2",
          resolvedTheme === 'cosmic' ? "cosmic-text" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
        )}>
          {t('settings.performanceTitle')}
        </h2>
        <p className={cn(
          "text-sm",
          resolvedTheme === 'cosmic' ? "text-cyan-200" : "text-muted-foreground"
        )}>
          {t('settings.performanceDescription')}
        </p>
      </div>
      
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div className="space-y-0.5">
            <Label>{t('settings.enableQueryOptimization')}</Label>
            <p className="text-sm text-muted-foreground">
              {t('settings.queryOptimizationDescription')}
            </p>
          </div>
          <Switch
            checked={settings.enable_query_optimization || false}
            onCheckedChange={(checked) => handleSettingChange('enable_query_optimization', checked)}
          />
        </div>
        
        <div className="flex items-center justify-between">
          <div className="space-y-0.5">
            <Label>{t('settings.enableLazyLoading')}</Label>
            <p className="text-sm text-muted-foreground">
              {t('settings.lazyLoadingDescription')}
            </p>
          </div>
          <Switch
            checked={settings.enable_lazy_loading || false}
            onCheckedChange={(checked) => handleSettingChange('enable_lazy_loading', checked)}
          />
        </div>
      </div>
    </div>
  );

  const renderQueryExecutionSettings = () => (
    <div className="space-y-6">
      {/* Section Header */}
      <div className="mb-6">
        <h2 className={cn(
          "text-2xl font-bold mb-2",
          resolvedTheme === 'cosmic' ? "cosmic-text" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
        )}>
          {t('settings.queryExecutionTitle')}
        </h2>
        <p className={cn(
          "text-sm",
          resolvedTheme === 'cosmic' ? "text-cyan-200" : "text-muted-foreground"
        )}>
          {t('settings.queryExecutionDescription')}
        </p>
      </div>
      
      <div className="space-y-4">
        <div className="space-y-2">
          <Label>{t('settings.queryTimeout')}</Label>
          <Input
            type="number"
            value={settings.query_timeout || 30}
            onChange={(e) => handleSettingChange('query_timeout', parseInt(e.target.value))}
            placeholder="30"
            className={cn(
              resolvedTheme === 'cosmic' ? "cosmic-input" : "",
              resolvedTheme === 'dark' ? "bg-gray-800 border-gray-600" : ""
            )}
          />
          <p className="text-xs text-muted-foreground">{t('settings.queryTimeoutHelp')}</p>
        </div>
        
        <div className="space-y-2">
          <Label>{t('settings.maxRowsLimit')}</Label>
          <Input
            type="number"
            value={settings.max_rows_limit || 10000}
            onChange={(e) => handleSettingChange('max_rows_limit', parseInt(e.target.value))}
            placeholder="10000"
            className={cn(
              resolvedTheme === 'cosmic' ? "cosmic-input" : "",
              resolvedTheme === 'dark' ? "bg-gray-800 border-gray-600" : ""
            )}
          />
          <p className="text-xs text-muted-foreground">{t('settings.maxRowsLimitHelp')}</p>
        </div>
      </div>
    </div>
  );

  const renderDataGovernanceSettings = () => (
    <div className="space-y-6">
      {/* Section Header */}
      <div className="mb-6">
        <h2 className={cn(
          "text-2xl font-bold mb-2",
          resolvedTheme === 'cosmic' ? "cosmic-text" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
        )}>
          {t('settings.dataGovernanceTitle')}
        </h2>
        <p className={cn(
          "text-sm",
          resolvedTheme === 'cosmic' ? "text-cyan-200" : "text-muted-foreground"
        )}>
          {t('settings.dataGovernanceDescription')}
        </p>
      </div>
      
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div className="space-y-0.5">
            <Label>{t('settings.enableDataEncryption')}</Label>
            <p className="text-sm text-muted-foreground">
              {t('settings.dataEncryptionDescription')}
            </p>
          </div>
          <Switch
            checked={settings.enable_data_encryption || false}
            onCheckedChange={(checked) => handleSettingChange('enable_data_encryption', checked)}
          />
        </div>
        
        <div className="flex items-center justify-between">
          <div className="space-y-0.5">
            <Label>{t('settings.enableAuditLogging')}</Label>
            <p className="text-sm text-muted-foreground">
              {t('settings.auditLoggingDescription')}
            </p>
          </div>
          <Switch
            checked={settings.enable_audit_logging || false}
            onCheckedChange={(checked) => handleSettingChange('enable_audit_logging', checked)}
          />
        </div>
        
        <div className="flex items-center justify-between">
          <div className="space-y-0.5">
            <Label>{t('settings.enableDataMasking')}</Label>
            <p className="text-sm text-muted-foreground">
              {t('settings.dataMaskingDescription')}
            </p>
          </div>
          <Switch
            checked={settings.enable_data_masking || false}
            onCheckedChange={(checked) => handleSettingChange('enable_data_masking', checked)}
          />
        </div>
      </div>
    </div>
  );

  const renderCachingSettings = () => (
    <div className="space-y-6">
      {/* Section Header */}
      <div className="mb-6">
        <h2 className={cn(
          "text-2xl font-bold mb-2",
          resolvedTheme === 'cosmic' ? "cosmic-text" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
        )}>
          {t('settings.cachingTitle')}
        </h2>
        <p className={cn(
          "text-sm",
          resolvedTheme === 'cosmic' ? "text-cyan-200" : "text-muted-foreground"
        )}>
          {t('settings.cachingDescription')}
        </p>
      </div>
      
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div className="space-y-0.5">
            <Label>{t('settings.enableQueryCache')}</Label>
            <p className="text-sm text-muted-foreground">
              {t('settings.queryCacheDescription')}
            </p>
          </div>
          <Switch
            checked={settings.enable_query_cache || false}
            onCheckedChange={(checked) => handleSettingChange('enable_query_cache', checked)}
          />
        </div>
        
        <div className="space-y-2">
          <Label>{t('settings.cacheTTL')}</Label>
          <Input
            type="number"
            value={settings.cache_ttl || 3600}
            onChange={(e) => handleSettingChange('cache_ttl', parseInt(e.target.value))}
            placeholder="3600"
            className={cn(
              resolvedTheme === 'cosmic' ? "cosmic-input" : "",
              resolvedTheme === 'dark' ? "bg-gray-800 border-gray-600" : ""
            )}
          />
          <p className="text-xs text-muted-foreground">{t('settings.cacheTTLHelp')}</p>
        </div>
      </div>
    </div>
  );

  const renderIntegrationsSettings = () => (
    <div className="space-y-6">
      {/* Section Header */}
      <div className="mb-6">
        <h2 className={cn(
          "text-2xl font-bold mb-2",
          resolvedTheme === 'cosmic' ? "cosmic-text" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
        )}>
          {t('settings.integrationsTitle')}
        </h2>
        <p className={cn(
          "text-sm",
          resolvedTheme === 'cosmic' ? "text-cyan-200" : "text-muted-foreground"
        )}>
          {t('settings.integrationsDescription')}
        </p>
      </div>
      
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div className="space-y-0.5">
            <Label>{t('settings.enableSlackIntegration')}</Label>
            <p className="text-sm text-muted-foreground">
              {t('settings.slackIntegrationDescription')}
            </p>
          </div>
          <Switch
            checked={settings.enable_slack || false}
            onCheckedChange={(checked) => handleSettingChange('enable_slack', checked)}
          />
        </div>
        
        <div className="flex items-center justify-between">
          <div className="space-y-0.5">
            <Label>{t('settings.enableWebhooks')}</Label>
            <p className="text-sm text-muted-foreground">
              {t('settings.webhooksDescription')}
            </p>
          </div>
          <Switch
            checked={settings.enable_webhooks || false}
            onCheckedChange={(checked) => handleSettingChange('enable_webhooks', checked)}
          />
        </div>
      </div>
    </div>
  );

  const renderNotificationsSettings = () => (
    <div className="space-y-6">
      {/* Section Header */}
      <div className="mb-6">
        <h2 className={cn(
          "text-2xl font-bold mb-2",
          resolvedTheme === 'cosmic' ? "cosmic-text" : resolvedTheme === 'dark' ? "text-white" : "text-gray-900"
        )}>
          {t('settings.notificationsTitle')}
        </h2>
        <p className={cn(
          "text-sm",
          resolvedTheme === 'cosmic' ? "text-cyan-200" : "text-muted-foreground"
        )}>
          {t('settings.notificationsDescription')}
        </p>
      </div>
      
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div className="space-y-0.5">
            <Label>{t('settings.enableEmailNotifications')}</Label>
            <p className="text-sm text-muted-foreground">
              {t('settings.emailNotificationsDescription')}
            </p>
          </div>
          <Switch
            checked={settings.enable_email_notifications || false}
            onCheckedChange={(checked) => handleSettingChange('enable_email_notifications', checked)}
          />
        </div>
        
        <div className="flex items-center justify-between">
          <div className="space-y-0.5">
            <Label>{t('settings.enablePushNotifications')}</Label>
            <p className="text-sm text-muted-foreground">
              {t('settings.pushNotificationsDescription')}
            </p>
          </div>
          <Switch
            checked={settings.enable_push_notifications || false}
            onCheckedChange={(checked) => handleSettingChange('enable_push_notifications', checked)}
          />
        </div>
      </div>
    </div>
  );

  const renderSettingsContent = () => {
    switch (selectedCategory) {
      case 'general':
        return renderGeneralSettings();
      case 'security':
        return renderSecuritySettings();
      case 'performance':
        return renderPerformanceSettings();
      case 'ai_models':
        return renderAISettings();
      case 'query_execution':
        return renderQueryExecutionSettings();
      case 'data_governance':
        return renderDataGovernanceSettings();
      case 'caching':
        return renderCachingSettings();
      case 'integrations':
        return renderIntegrationsSettings();
      case 'notifications':
        return renderNotificationsSettings();
      case 'appearance':
        return renderAppearanceSettings();
      default:
        return renderGeneralSettings();
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-screen">
        <div className="flex items-center space-x-2">
          <Loader2 className="h-6 w-6 animate-spin" />
          <span>{t('settings.loading')}</span>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background">
      <div className="container mx-auto px-4 py-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold mb-2">{t('settings.title')}</h1>
          <p className="text-muted-foreground">{t('settings.description')}</p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
          {/* Settings Categories Sidebar */}
          <div className="lg:col-span-1">
            <Card>
              <CardContent className="p-4">
                <div className="space-y-2">
                  <h3 className="font-semibold mb-4">{t('settings.categories')}</h3>
                  {categories.map((category) => {
                    const Icon = category.icon;
                    return (
                      <button
                        key={category.id}
                        onClick={() => setSelectedCategory(category.id)}
                        className={`w-full flex items-center space-x-3 px-3 py-2 rounded-lg text-left transition-colors ${
                          selectedCategory === category.id
                            ? 'bg-primary text-primary-foreground'
                            : 'hover:bg-muted'
                        }`}
                      >
                        <Icon className="h-5 w-5" />
                        <span className="capitalize">{t(`settings.${category.name}`)}</span>
                      </button>
                    );
                  })}
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Settings Content */}
          <div className="lg:col-span-3">
            <Card>
              <CardContent className="p-6">
                <div className="flex items-center justify-between mb-6">
                  <div className="flex items-center space-x-3">
                    {(() => {
                      const category = categories.find(c => c.id === selectedCategory);
                      const Icon = category?.icon;
                      return Icon ? <Icon className="h-6 w-6" /> : null;
                    })()}
                    <h2 className="text-2xl font-semibold capitalize">
                      {t(`settings.${selectedCategory}`)}
                    </h2>
                  </div>
                  
                  <div className="flex items-center space-x-2">
                    <Tabs value={settingsLevel} onValueChange={(value: any) => setSettingsLevel(value)}>
                      <TabsList>
                        <TabsTrigger value="user">{t('settings.user')}</TabsTrigger>
                        {isAdmin && <TabsTrigger value="tenant">{t('settings.tenant')}</TabsTrigger>}
                        {isSuperAdmin && <TabsTrigger value="system">{t('settings.system')}</TabsTrigger>}
                      </TabsList>
                    </Tabs>
                  </div>
                </div>

                {renderSettingsContent()}

                {/* Action Buttons */}
                <div className="flex items-center justify-between pt-6 border-t">
                  <div className="flex items-center space-x-2">
                    <Button
                      variant="outline"
                      onClick={resetToDefaults}
                      disabled={saving}
                      className={cn(
                        resolvedTheme === 'cosmic' 
                          ? "border-cyan-500/50 hover:bg-cyan-500/10 hover:border-cyan-400" 
                          : resolvedTheme === 'dark'
                          ? "border-gray-600 hover:bg-gray-700"
                          : ""
                      )}
                    >
                      <ArrowPathIcon className="h-4 w-4 mr-2" />
                      {t('settings.resetToDefaults')}
                    </Button>
                  </div>
                  
                  <div className="flex items-center space-x-2">
                    {hasChanges && (
                      <Badge variant="secondary" className="mr-2">
                        <ExclamationTriangleIcon className="h-3 w-3 mr-1" />
                        {t('settings.unsavedChanges')}
                      </Badge>
                    )}
                    <Button
                      onClick={saveSettings}
                      disabled={!hasChanges || saving}
                      className={cn(
                        resolvedTheme === 'cosmic' 
                          ? "bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-600 hover:to-blue-700 text-white shadow-lg shadow-cyan-500/25" 
                          : resolvedTheme === 'dark'
                          ? "bg-gradient-to-r from-gray-600 to-gray-700 hover:from-gray-700 hover:to-gray-800 text-white"
                          : "bg-gradient-to-r from-blue-500 to-blue-600 hover:from-blue-600 hover:to-blue-700 text-white"
                      )}
                    >
                      {saving ? (
                        <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                      ) : (
                        <CheckIcon className="h-4 w-4 mr-2" />
                      )}
                      {t('settings.save')}
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
};
