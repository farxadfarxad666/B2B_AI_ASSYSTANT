import { format as dateFnsFormat } from 'date-fns';
import { enUS, ru, az } from 'date-fns/locale';

// Map language codes to date-fns locales
const localeMap: Record<string, any> = {
  en: enUS,
  ru: ru,
  az: az
};

interface FormatOptions {
  language?: string;
  dateFormat?: string;
  timeFormat?: string;
  timezone?: string;
}

/**
 * Format a date according to user preferences
 */
export function formatDate(
  date: Date | string | number,
  options: FormatOptions = {}
): string {
  const {
    language = 'en',
    dateFormat = 'yyyy-MM-dd'
  } = options;

  const dateObj = typeof date === 'string' || typeof date === 'number' 
    ? new Date(date) 
    : date;

  // Map user date format preference to date-fns format
  const formatMap: Record<string, string> = {
    'YYYY-MM-DD': 'yyyy-MM-dd',
    'MM/DD/YYYY': 'MM/dd/yyyy',
    'DD/MM/YYYY': 'dd/MM/yyyy',
    'DD.MM.YYYY': 'dd.MM.yyyy'
  };

  const format = formatMap[dateFormat] || 'yyyy-MM-dd';
  const locale = localeMap[language] || enUS;

  try {
    return dateFnsFormat(dateObj, format, { locale });
  } catch (error) {
    console.error('Date formatting error:', error);
    return dateObj.toLocaleDateString();
  }
}

/**
 * Format a time according to user preferences
 */
export function formatTime(
  date: Date | string | number,
  options: FormatOptions = {}
): string {
  const {
    language = 'en',
    timeFormat = '24h'
  } = options;

  const dateObj = typeof date === 'string' || typeof date === 'number' 
    ? new Date(date) 
    : date;

  const format = timeFormat === '12h' ? 'h:mm a' : 'HH:mm';
  const locale = localeMap[language] || enUS;

  try {
    return dateFnsFormat(dateObj, format, { locale });
  } catch (error) {
    console.error('Time formatting error:', error);
    return dateObj.toLocaleTimeString();
  }
}

/**
 * Format a date and time according to user preferences
 */
export function formatDateTime(
  date: Date | string | number,
  options: FormatOptions = {}
): string {
  const formattedDate = formatDate(date, options);
  const formattedTime = formatTime(date, options);
  return `${formattedDate} ${formattedTime}`;
}

/**
 * Format a number according to locale
 */
export function formatNumber(
  value: number,
  language: string = 'en',
  options?: Intl.NumberFormatOptions
): string {
  const localeCode = language === 'az' ? 'az-AZ' : language === 'ru' ? 'ru-RU' : 'en-US';
  
  try {
    return new Intl.NumberFormat(localeCode, options).format(value);
  } catch (error) {
    console.error('Number formatting error:', error);
    return value.toString();
  }
}

/**
 * Format currency according to locale and currency code
 */
export function formatCurrency(
  value: number,
  language: string = 'en',
  currency: string = 'USD'
): string {
  const localeCode = language === 'az' ? 'az-AZ' : language === 'ru' ? 'ru-RU' : 'en-US';
  
  try {
    return new Intl.NumberFormat(localeCode, {
      style: 'currency',
      currency: currency
    }).format(value);
  } catch (error) {
    console.error('Currency formatting error:', error);
    return `${currency} ${value.toFixed(2)}`;
  }
}

/**
 * Format relative time (e.g., "2 hours ago", "in 3 days")
 */
export function formatRelativeTime(
  date: Date | string | number,
  language: string = 'en'
): string {
  const dateObj = typeof date === 'string' || typeof date === 'number' 
    ? new Date(date) 
    : date;
  
  const localeCode = language === 'az' ? 'az-AZ' : language === 'ru' ? 'ru-RU' : 'en-US';
  const rtf = new Intl.RelativeTimeFormat(localeCode, { numeric: 'auto' });
  
  const now = new Date();
  const diffInSeconds = Math.floor((dateObj.getTime() - now.getTime()) / 1000);
  
  const units: [Intl.RelativeTimeFormatUnit, number][] = [
    ['year', 365 * 24 * 60 * 60],
    ['month', 30 * 24 * 60 * 60],
    ['week', 7 * 24 * 60 * 60],
    ['day', 24 * 60 * 60],
    ['hour', 60 * 60],
    ['minute', 60],
    ['second', 1]
  ];
  
  for (const [unit, secondsInUnit] of units) {
    if (Math.abs(diffInSeconds) >= secondsInUnit) {
      const value = Math.floor(diffInSeconds / secondsInUnit);
      return rtf.format(value, unit);
    }
  }
  
  return rtf.format(0, 'second');
}

/**
 * Create a formatter hook that can be used in components
 */
export function useFormatters(userSettings?: {
  language?: string;
  dateFormat?: string;
  timeFormat?: string;
  timezone?: string;
  currency?: string;
}) {
  const options: FormatOptions = {
    language: userSettings?.language || 'en',
    dateFormat: userSettings?.dateFormat || 'YYYY-MM-DD',
    timeFormat: userSettings?.timeFormat || '24h',
    timezone: userSettings?.timezone || 'UTC'
  };

  return {
    formatDate: (date: Date | string | number) => formatDate(date, options),
    formatTime: (date: Date | string | number) => formatTime(date, options),
    formatDateTime: (date: Date | string | number) => formatDateTime(date, options),
    formatNumber: (value: number, formatOptions?: Intl.NumberFormatOptions) => 
      formatNumber(value, options.language, formatOptions),
    formatCurrency: (value: number) => 
      formatCurrency(value, options.language, userSettings?.currency || 'USD'),
    formatRelativeTime: (date: Date | string | number) => 
      formatRelativeTime(date, options.language)
  };
}