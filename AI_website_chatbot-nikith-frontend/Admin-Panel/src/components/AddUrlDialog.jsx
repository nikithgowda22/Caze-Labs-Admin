// AddUrlDialog.jsx
import React, { useState } from 'react';
import { Plus, X } from 'lucide-react';
import * as Dialog from '@radix-ui/react-dialog';

export function AddUrlDialog({ onAddUrl }) {
  const [url, setUrl] = useState('');

  const handleSubmit = () => {
    if (!url.trim()) return;
    onAddUrl(url.trim());
    setUrl('');
  };

  return (
    <Dialog.Root>
      <Dialog.Trigger asChild>
        <button className="px-2 py-1.5 bg-black text-white rounded-sm text-sm font-medium flex items-center gap-1 hover:bg-gray-800 transition-colors leading-none">
          <Plus className="w-4 h-4" /> Add URL
        </button>

      </Dialog.Trigger>

      <Dialog.Portal>
        <Dialog.Overlay className="bg-black/50 data-[state=open]:animate-in data-[state=closed]:animate-out data-[state=closed]:fade-out-0 data-[state=open]:fade-in-0 fixed inset-0 z-50" />
        <Dialog.Content className="data-[state=open]:animate-in data-[state=closed]:animate-out data-[state=closed]:fade-out-0 data-[state=open]:fade-in-0 data-[state=closed]:zoom-out-95 data-[state=open]:zoom-in-95 fixed top-1/2 left-1/2 max-h-[85vh] w-[90vw] max-w-[480px] -translate-x-1/2 -translate-y-1/2 rounded-lg bg-white p-6 shadow-xl z-50 focus:outline-none">
          <Dialog.Close asChild>
            <button className="absolute top-4 right-4 rounded-full p-1 hover:bg-gray-100 transition-colors" aria-label="Close">
              <X className="w-5 h-5 text-gray-500" />
            </button>
          </Dialog.Close>

          <Dialog.Title className="text-xl font-semibold text-gray-900 mb-2">
            Add New URL for Processing
          </Dialog.Title>
          <Dialog.Description className="text-sm text-gray-600 mb-6">
            Enter the complete URL you want to add to the crawl list
          </Dialog.Description>

          <div className="space-y-4">
            <div>
              <label htmlFor="url-input" className="block text-sm font-medium text-gray-700 mb-2">
                URL
              </label>
              <input
                id="url-input"
                type="url"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://example.com/page"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent"
              />
              <p className="mt-2 text-xs text-gray-500">
                Enter the complete URL you want to add to the crawl list
              </p>
            </div>
          </div>

          <div className="mt-6 flex justify-end gap-3">
            <Dialog.Close asChild>
              <button className="px-4 py-2 bg-gray-100 text-gray-700 rounded-md hover:bg-gray-200 transition-colors font-medium">
                Cancel
              </button>
            </Dialog.Close>

            <Dialog.Close asChild>
              <button
                onClick={handleSubmit}
                className="px-4 py-2 bg-gray-700 text-white rounded-md hover:bg-gray-800 transition-colors font-medium"
              >
                Add URL
              </button>
            </Dialog.Close>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}