import React, { useState } from 'react';
import * as Dialog from '@radix-ui/react-dialog';
import { Calendar, X, Check } from 'lucide-react';

export function ScheduleCrawlDialog({ disabled, selectedCount, className, onSchedule }) {
    const [open, setOpen] = useState(false);
    const [frequency, setFrequency] = useState('daily');

    const handleConfirm = () => {
        // Call the parent function with the selected frequency
        onSchedule(frequency);
        setOpen(false);
    };

    return (
        <Dialog.Root open={open} onOpenChange={setOpen}>
            <Dialog.Trigger asChild>
                <button disabled={disabled} className={className}>
                    <Calendar className="w-4 h-4 mr-2" />
                    Schedule Crawl
                </button>
            </Dialog.Trigger>
            <Dialog.Portal>
                <Dialog.Overlay className="bg-black/50 fixed inset-0 z-50" />
                <Dialog.Content className="fixed top-1/2 left-1/2 max-w-md w-full -translate-x-1/2 -translate-y-1/2 rounded-lg bg-white p-6 shadow-xl z-50">
                    <div className="flex justify-between items-center mb-4">
                        <Dialog.Title className="text-lg font-semibold text-gray-900">
                            Schedule Crawl
                        </Dialog.Title>
                        <Dialog.Close asChild>
                            <button className="text-gray-400 hover:text-gray-500">
                                <X className="w-5 h-5" />
                            </button>
                        </Dialog.Close>
                    </div>

                    <div className="space-y-4">
                        <p className="text-sm text-gray-600">
                            Schedule crawling for <strong>{selectedCount}</strong> selected URL(s).
                        </p>

                        <div>
                            <label className="block text-sm font-medium text-gray-700 mb-2">Frequency</label>
                            <select
                                value={frequency}
                                onChange={(e) => setFrequency(e.target.value)}
                                className="w-full border-gray-300 rounded-md shadow-sm focus:border-indigo-500 focus:ring-indigo-500 px-3 py-2 border"
                            >
                                <option value="hourly">Hourly</option>
                                <option value="daily">Daily</option>
                                <option value="weekly">Weekly</option>
                                <option value="monthly">Monthly</option>
                            </select>
                        </div>

                        <div className="flex justify-end gap-3 mt-6">
                            <Dialog.Close asChild>
                                <button className="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50">
                                    Cancel
                                </button>
                            </Dialog.Close>
                            <button
                                onClick={handleConfirm}
                                className="px-4 py-2 text-sm font-medium text-white bg-indigo-600 rounded-md hover:bg-indigo-700 flex items-center"
                            >
                                <Check className="w-4 h-4 mr-2" />
                                Enable Schedule
                            </button>
                        </div>
                    </div>
                </Dialog.Content>
            </Dialog.Portal>
        </Dialog.Root>
    );
}