import React from 'react';
import { SitemapGenerator } from '../components/SitemapGenerator';
import { DocumentUploader } from '../components/DocumentUploader';
import { GlobalConfiguration } from '../components/GlobalConfiguration';
import { DatabaseIcon } from 'lucide-react';

export default function AdminPanel() {
  return (
    <div className="bg-gray-50 min-h-screen font-sans text-gray-800">
      <header className="bg-white border-b border-gray-200">
        <div className="max-w-screen-2xl mx-auto px-6 py-4">
          <div className="flex items-start gap-3">
            <div className="bg-black w-10 h-10 flex items-center justify-center rounded-md mt-3">
              <DatabaseIcon className="w-6 h-6 text-white" />
            </div>
            <div>
              <h2 className="text-[24px] font-normal text-gray-900">
                Content Indexing & Processing Admin Panel
              </h2>
              <p className="text-[18px] text-gray-500">
                Manage sitemap generation and PDF document pipeline
              </p>
            </div>
          </div>
        </div>
      </header>


      <main className="max-w-screen-2xl mx-auto p-6">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Site Map Generator */}
          <div className="lg:col-span-2 bg-white p-6 rounded-lg border border-gray-200 shadow-sm">
            <SitemapGenerator />
          </div>

          {/* Sidebar: Upload & Configuration */}
          <div className="lg:col-span-1 space-y-6">
            <DocumentUploader />
            <GlobalConfiguration />
          </div>
        </div>
      </main>
    </div>
  );
}