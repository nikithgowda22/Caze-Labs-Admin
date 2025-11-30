import React, { useState, useRef, useEffect } from 'react';
import {
  Settings,
  ChevronDown,
  ChevronUp,
  Save,
  RotateCw,
  Check,
  Plus,
  X
} from 'lucide-react';

const CustomSelect = ({ label, options, value, onChange, name, className = '' }) => {
  const [isOpen, setIsOpen] = useState(false);
  const ref = useRef(null);
  const selectedOption = (options || []).find(option => option.value === value);

  useEffect(() => {
    const handleClickOutside = (event) => {
      if (ref.current && !ref.current.contains(event.target)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [ref]);

  const handleSelect = (optionValue) => {
    onChange({ target: { name, value: optionValue } });
    setIsOpen(false);
  };

  return (
    <div className="relative" ref={ref}>
      <label htmlFor={name} className="block text-sm font-medium text-gray-700 mb-1">
        {label}
      </label>

      {/* Button */}
      <button
        type="button"
        id={name}
        onClick={() => setIsOpen(!isOpen)}
        className={`w-full flex justify-between items-center px-3 py-2 pr-2 text-left border border-gray-300 rounded-md shadow-sm focus:ring-indigo-500 focus:border-indigo-500 ${className}`}
      >
        <span className="whitespace-nowrap overflow-hidden text-ellipsis">
          {selectedOption ? selectedOption.label : 'Select...'}
        </span>
        <ChevronDown
          className={`w-5 h-5 text-gray-500 transition-transform ${isOpen ? 'rotate-180' : ''}`}
        />
      </button>

      {/* Dropdown */}
      {isOpen && (
        <div
          className="absolute z-10 mt-1 bg-white border border-gray-200 rounded-md shadow-lg w-max min-w-full max-w-[300px]"
        >
          <ul className="py-1">
            {(options || []).map((option) => {
              const isSelected = option.value === value;
              return (
                <li
                  key={option.value}
                  onClick={() => handleSelect(option.value)}
                  className={`flex items-center justify-between gap-3 px-4 py-2 text-sm text-gray-800 cursor-pointer ${isSelected
                    ? 'bg-gray-100 font-medium text-gray-900'
                    : 'hover:bg-gray-50'
                    }`}
                >
                  <span className="whitespace-nowrap">{option.label}</span>
                  {isSelected && <Check className="w-4 h-4 text-indigo-600 shrink-0" />}
                </li>
              );
            })}
          </ul>
        </div>
      )}
    </div>
  );
};

const ConfigSection = ({ title, isOpen, onToggle, children }) => (
  <div className="border border-gray-200 rounded-lg shadow-sm">
    <button
      onClick={onToggle}
      className="flex justify-between items-center w-full p-4 text-left text-gray-700 hover:bg-gray-50 focus:outline-none"
    >
      <span className="font-semibold text-sm">{title}</span>
      {isOpen ? <ChevronUp className="w-5 h-5 text-gray-500" /> : <ChevronDown className="w-5 h-5 text-gray-500" />}
    </button>
    {isOpen && (
      <div className="p-4 bg-white border-t border-gray-200">
        {children}
      </div>
    )}
  </div>
);

const InputField = ({ label, type = "text", value, name, onChange, placeholder, description, className = '' }) => (
  <div className="mb-4 last:mb-0">
    <label htmlFor={name} className="block text-sm font-medium text-gray-700 mb-1">{label}</label>
    <input
      type={type}
      id={name}
      name={name}
      value={value}
      onChange={onChange}
      placeholder={placeholder}
      className={`w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:ring-indigo-500 focus:border-indigo-500 ${className}`}
    />
    {description && <p className="mt-1 text-xs text-gray-500">{description}</p>}
  </div>
);

const ToggleSwitch = ({ label, enabled, onChange, name, description }) => (
  <div className="flex items-center justify-between mb-4 last:mb-0">
    <div>
      <label htmlFor={name} className="block text-sm font-medium text-gray-700">{label}</label>
      <p className="text-xs text-gray-500">{description}</p>
    </div>
    <button
      type="button"
      onClick={() => onChange({ target: { name, value: !enabled } })}
      className={`${enabled ? 'bg-indigo-600' : 'bg-gray-200'} relative inline-flex items-center h-6 rounded-full w-11 transition-colors focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500`}
      id={name}
    >
      <span className={`${enabled ? 'translate-x-6' : 'translate-x-1'} inline-block w-4 h-4 transform bg-white rounded-full transition-transform`} />
    </button>
  </div>
);

export function GlobalConfiguration() {
  const defaultSettings = {
    apiConfigurations: [
      { id: 1, name: '', endpointUrl: '', apiKey: '' }
    ],
    crawlDepth: '3',
    maxPages: '500',
    requestTimeout: '30',
    storageType: 'gcs',
    storageBucket: 'my-pdf-pipeline',
    pipelineTimeout: '300',
    enableScheduledCrawling: true,
    crawlFrequency: 'daily',
    enableEmailNotifications: false,
    notificationEmail: 'admin@example.com'
  };

  const [openSection, setOpenSection] = useState(null);
  const [settings, setSettings] = useState(defaultSettings);

  const crawlDepthOptions = [
    { value: '1', label: '1 level' },
    { value: '2', label: '2 levels' },
    { value: '3', label: '3 levels' },
    { value: '5', label: '5 levels' },
    { value: 'Unlimited', label: 'Unlimited' },
  ];
  const storageTypeOptions = [
    { value: 's3', label: 'Amazon S3' },
    { value: 'azure', label: 'Azure Blob Storage' },
    { value: 'gcs', label: 'Google Cloud Storage' },
    { value: 'local', label: 'Local Storage' },
  ];
  const crawlFrequencyOptions = [
    { value: 'hourly', label: 'Hourly' },
    { value: 'daily', label: 'Daily' },
    { value: 'weekly', label: 'Weekly' },
    { value: 'monthly', label: 'Monthly' },
  ];

  const handleToggleSection = (title) => {
    setOpenSection(openSection === title ? null : title);
  };

  // top-level input handler
  const handleInputChange = (e) => {
    const { name, value, type, checked } = e.target;
    setSettings(prev => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value
    }));
  };

  // toggle-like handler where onChange provides name + value directly
  const handleToggleChange = (e) => {
    const { name, value } = e.target;
    setSettings(prev => ({
      ...prev,
      [name]: value
    }));
  };

  // API configs management
  const handleApiConfigChange = (id, field, value) => {
    setSettings(prev => ({
      ...prev,
      apiConfigurations: (prev.apiConfigurations || []).map(config =>
        config.id === id ? { ...config, [field]: value } : config
      )
    }));
  };

  const handleAddApiConfig = () => {
    const newConfig = {
      id: Date.now(),
      name: '',
      endpointUrl: '',
      apiKey: ''
    };
    setSettings(prev => ({
      ...prev,
      apiConfigurations: [...(prev.apiConfigurations || []), newConfig]
    }));
  };

  const handleRemoveApiConfig = (id) => {
    setSettings(prev => ({
      ...prev,
      apiConfigurations: (prev.apiConfigurations || []).filter(config => config.id !== id)
    }));
  };

  const handleSave = () => {
    console.log("Saving settings:", settings);
    alert("Settings saved successfully!");
  };

  const handleReset = () => {
    console.log("Resetting settings to default.");
    setSettings(defaultSettings);
    alert("Settings have been reset to default.");
  };

  const sections = [
    {
      title: 'API & Authentication',
      content: (
        <div className="space-y-4">
          {(settings?.apiConfigurations ?? []).map((config) => (
            <div key={config.id} className="p-4 border border-gray-200 rounded-md bg-white relative">
              <button
                onClick={() => handleRemoveApiConfig(config.id)}
                className="absolute top-2 right-2 text-gray-400 hover:text-red-600"
                type="button"
              >
                <X size={16} />
              </button>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <InputField
                  label="Service Name"
                  type="text"
                  value={config.name}
                  onChange={(e) => handleApiConfigChange(config.id, 'name', e.target.value)}
                  placeholder="e.g., Geocoding API"
                  className="bg-gray-100"
                />
                <InputField
                  label="API Key"
                  type="password"
                  value={config.apiKey}
                  onChange={(e) => handleApiConfigChange(config.id, 'apiKey', e.target.value)}
                  placeholder="Enter API Key"
                  className="bg-gray-100"
                />
              </div>
              <div className="mt-4">
                <InputField
                  label="Endpoint URL"
                  type="text"
                  value={config.endpointUrl}
                  onChange={(e) => handleApiConfigChange(config.id, 'endpointUrl', e.target.value)}
                  placeholder="https://api.service.com/v1"
                  className="bg-gray-100"
                />
              </div>
            </div>
          ))}
          <button
            onClick={handleAddApiConfig}
            className="w-full mt-2 px-4 py-2 text-sm font-medium text-gray-700 bg-gray-100 border border-dashed border-gray-300 rounded-md hover:bg-gray-200 flex items-center justify-center"
            type="button"
          >
            <Plus className="w-4 h-4 mr-2" />
            Add API Configuration
          </button>
        </div>
      )
    },
    {
      title: 'Web Crawler Settings',
      content: (
        <>
          <div className="grid grid-cols-2 gap-4">
            <CustomSelect
              label="Crawl Depth Limit"
              name="crawlDepth"
              value={settings.crawlDepth}
              onChange={handleInputChange}
              options={crawlDepthOptions}
              className="bg-gray-100"
            />

            <InputField
              label="Maximum Pages"
              type="number"
              name="maxPages"
              value={settings.maxPages}
              onChange={handleInputChange}
              className="bg-gray-100"
            />
          </div>
          <div className="mt-4">
            <InputField
              label="Request Timeout (seconds)"
              type="number"
              name="requestTimeout"
              value={settings.requestTimeout}
              onChange={handleInputChange}
              className="bg-gray-100"
            />
          </div>
        </>
      )
    },
    {
      title: 'Pipeline Settings',
      content: (
        <>
          <p className="text-sm text-gray-600 mb-4">Configure processing pipeline for both URL crawling and PDF document processing</p>
          <div className="grid grid-cols-2 gap-4">
            <CustomSelect
              label="Storage Type"
              name="storageType"
              value={settings.storageType}
              onChange={handleInputChange}
              options={storageTypeOptions}
              className="bg-gray-100"
            />

            <InputField
              label="Storage Bucket"
              name="storageBucket"
              value={settings.storageBucket}
              onChange={handleInputChange}
              className="bg-gray-100"
            />
          </div>
          <div className="mt-4">
            <InputField
              label="Pipeline Timeout (seconds)"
              type="number"
              name="pipelineTimeout"
              value={settings.pipelineTimeout}
              onChange={handleInputChange}
              description="Maximum time allowed for processing URLs and PDFs"
              className="bg-gray-100"
            />
          </div>
        </>
      )
    },
    {
      title: 'Scheduled Tasks',
      content: (
        <>
          <ToggleSwitch
            label="Enable Scheduled Crawling"
            name="enableScheduledCrawling"
            enabled={settings.enableScheduledCrawling}
            onChange={handleToggleChange}
            description="Automatically crawl sites on a schedule"
          />
          {settings.enableScheduledCrawling && (
            <div className="mt-4">
              <CustomSelect
                label="Crawl Frequency"
                name="crawlFrequency"
                value={settings.crawlFrequency}
                onChange={handleInputChange}
                options={crawlFrequencyOptions}
                className="bg-gray-100"
              />
            </div>
          )}
        </>
      )
    },
    {
      title: 'Notifications',
      content: (
        <>
          <ToggleSwitch
            label="Email Notifications"
            name="enableEmailNotifications"
            enabled={settings.enableEmailNotifications}
            onChange={handleToggleChange}
            description="Receive alerts for errors and completions"
          />
          {settings.enableEmailNotifications && (
            <div className="mt-4">
              <InputField
                label="Notification Email"
                type="email"
                name="notificationEmail"
                value={settings.notificationEmail}
                onChange={handleInputChange}
                placeholder="admin@example.com"
                className="bg-gray-100"
              />
            </div>
          )}
        </>
      )
    },
  ];

  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm max-w-2xl mx-auto my-8">
      <div className="p-4 border-b border-gray-200">
        <h2 className="text-lg font-normal flex items-center text-gray-800">
          <Settings className="w-5 h-5 mr-3 text-gray-600" />
          Global Configuration
        </h2>
      </div>
      <div className="p-4 space-y-3 bg-gray-50/75">
        {sections.map(section => (
          <ConfigSection
            key={section.title}
            title={section.title}
            isOpen={openSection === section.title}
            onToggle={() => handleToggleSection(section.title)}
          >
            {section.content}
          </ConfigSection>
        ))}
      </div>
      <div className="p-4 bg-gray-50 border-t border-gray-200 flex items-center justify-between">
        <button
          onClick={handleSave}
          className="px-4 py-2 text-sm font-semibold text-white bg-gray-800 rounded-md hover:bg-black flex items-center"
          type="button"
        >
          <Save className="w-4 h-4 mr-2" />
          Save Settings
        </button>
        <button
          onClick={handleReset}
          className="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 flex items-center"
          type="button"
        >
          <RotateCw className="w-4 h-4 mr-2" />
          Reset to Defaults
        </button>
      </div>
    </div>
  );
}
