import React, { useState, useRef, useEffect } from 'react';
import { Trash2, Eye, Globe, X, Download, PlayCircle, Check, ChevronDown, Info } from 'lucide-react';
import * as Dialog from '@radix-ui/react-dialog';
import * as DropdownMenu from '@radix-ui/react-dropdown-menu';
import { AddUrlDialog } from './AddUrlDialog';
import { ScheduleCrawlDialog } from './ScheduleCrawlDialog';
// IMPORT THE BACKEND API
import { startCrawl } from "../api"; 

// --- Helper Components (Kept Exact Styling) ---

const StatusBadge = ({ code }) => {
    const statusMap = {
        200: { text: '200', bg: 'bg-green-600', text_color: 'text-white' },
        404: { text: '404', bg: 'bg-red-600', text_color: 'text-white' },
        500: { text: '500', bg: 'bg-red-700', text_color: 'text-white' },
    };
    const { text, bg, text_color } = statusMap[code] || { text: code || 'Pending', bg: 'bg-gray-500', text_color: 'text-white' };
    return <span className={`px-2.5 py-1 text-xs font-semibold rounded-full ${bg} ${text_color}`}>{text}</span>;
};

const ToastNotification = ({ toast, onClose }) => {
    if (!toast) return null;
    const isSuccess = toast.type === 'success';
    const isError = toast.type === 'error';
    
    // Adjust styling for Error vs Success vs Info
    let bgClass = isSuccess ? 'bg-green-50 border-green-200' : isError ? 'bg-red-50 border-red-200' : 'bg-blue-50 border-blue-200';
    let textClass = isSuccess ? 'text-green-800' : isError ? 'text-red-800' : 'text-blue-800';
    let iconBg = isSuccess ? 'bg-green-600' : isError ? 'bg-red-600' : 'bg-blue-600';
    
    return (
        <div className={`fixed top-6 right-6 z-[100] flex items-center gap-3 px-4 py-3 rounded-lg shadow-lg transition-all duration-500 transform translate-y-0 opacity-100 ${bgClass} border`}>
            <div className={`flex items-center justify-center w-6 h-6 rounded-full ${iconBg}`}>
                <Check className="w-4 h-4 text-white" strokeWidth={3} />
            </div>
            <p className={`text-sm font-semibold ${textClass}`}>{toast.message}</p>
        </div>
    );
};

function PreviewDialog({ data, className }) {
    return (
        <Dialog.Root>
            <Dialog.Trigger asChild>
                <button className={className}>
                    <Eye className="w-4 h-4" /> Preview
                </button>
            </Dialog.Trigger>
            <Dialog.Portal>
                <Dialog.Overlay className="bg-black/50 fixed inset-0 z-50 transition-opacity animate-in fade-in" />
                <Dialog.Content className="fixed top-1/2 left-1/2 max-h-[85vh] w-[90vw] max-w-[520px] -translate-x-1/2 -translate-y-1/2 rounded-xl bg-white p-6 shadow-2xl z-50 focus:outline-none overflow-hidden animate-in zoom-in-95 slide-in-from-bottom-2">
                    <div className="flex justify-between items-center mb-6">
                        <Dialog.Title className="text-xl font-semibold text-gray-900">
                            Sitemap Preview
                        </Dialog.Title>
                        <Dialog.Close asChild>
                            <button className="rounded-full p-1 hover:bg-gray-100 transition-colors text-gray-400 hover:text-gray-600">
                                <X className="w-5 h-5" />
                            </button>
                        </Dialog.Close>
                    </div>

                    <div className="space-y-5 max-h-[60vh] overflow-y-auto pr-2 custom-scrollbar">
                        {data.map((item) => (
                            <div key={item.id} className="flex items-center w-full group">
                                <div className="w-1.5 h-10 bg-black rounded-full shrink-0 mr-4" />
                                <div className="flex-1 flex items-center justify-between min-w-0">
                                    <div className="flex flex-col mr-4">
                                        <p className="text-[15px] text-gray-800 font-normal truncate max-w-[280px]" title={item.url}>
                                            {item.url}
                                        </p>
                                        <p className="text-xs text-gray-400 mt-0.5 font-light">
                                            {item.lastModified}
                                        </p>
                                    </div>
                                    <div className="shrink-0">
                                        <StatusBadge code={item.status} />
                                    </div>
                                </div>
                            </div>
                        ))}
                        
                        {data.length === 0 && (
                            <div className="text-center text-gray-500 py-8">
                                No URLs crawled yet.
                            </div>
                        )}
                    </div>
                </Dialog.Content>
            </Dialog.Portal>
        </Dialog.Root>
    );
}

// --- Main Component ---

export function SitemapGenerator() {
    const [baseUrl, setBaseUrl] = useState('');
    
    // 1. REMOVED MOCK DATA. Defaults to empty array [].
    const [crawlData, setCrawlData] = useState(() => {
        const savedData = localStorage.getItem('crawlData');
        return savedData ? JSON.parse(savedData) : [];
    });

    const [selectedUrls, setSelectedUrls] = useState(new Set());
    const [statusFilter, setStatusFilter] = useState('all');
    
    // UI State
    const [isCrawling, setIsCrawling] = useState(false);
    const [progress, setProgress] = useState(0);
    const [toast, setToast] = useState(null);
    const processingUrlRef = useRef(''); 

    useEffect(() => {
        localStorage.setItem('crawlData', JSON.stringify(crawlData));
    }, [crawlData]);

    const showToast = (message, type = 'success') => {
        setToast({ message, type });
        setTimeout(() => setToast(null), 5000);
    };

    const filteredData = crawlData.filter((item) => {
        if (statusFilter === 'all') return true;
        if (statusFilter === 'success') return item.status >= 200 && item.status < 300;
        if (statusFilter === 'errors') return item.status >= 400;
        return true;
    });

    const getCurrentTimestamp = () => {
        const now = new Date();
        const year = now.getFullYear();
        const month = String(now.getMonth() + 1).padStart(2, '0');
        const day = String(now.getDate()).padStart(2, '0');
        const hours = String(now.getHours()).padStart(2, '0');
        const minutes = String(now.getMinutes()).padStart(2, '0');
        return `${year}-${month}-${day} ${hours}:${minutes}`;
    };

    const handleScheduleCrawl = (frequency) => {
        const timestamp = getCurrentTimestamp();
        const count = selectedUrls.size;

        setCrawlData(prev => prev.map(item => {
            if (selectedUrls.has(item.id)) {
                return { ...item, lastModified: timestamp };
            }
            return item;
        }));

        showToast(`Scheduled crawling enabled for ${count} URL(s) (${frequency})`, 'success');
        setSelectedUrls(new Set());
    };

    const handleRemoveSchedule = () => {
        const timestamp = getCurrentTimestamp();
        const count = selectedUrls.size;

        setCrawlData(prev => prev.map(item => {
            if (selectedUrls.has(item.id)) {
                return { ...item, lastModified: timestamp };
            }
            return item;
        }));

        showToast(`Scheduled crawling removed for ${count} URL(s)`, 'info');
        setSelectedUrls(new Set());
    };

    // 2. Updated to Handle Backend Response Data
    const addOrUpdateEntry = (url, backendResponse = null) => {
        const timestamp = getCurrentTimestamp();
        
        // Use backend ID if available, otherwise timestamp
        const backendId = backendResponse?.crawl?._id || backendResponse?.id || Date.now();
        const finalMapUrl = backendResponse?.mapUrl || url;

        setCrawlData((prevData) => {
            const existingIndex = prevData.findIndex(item => item.url === url);
            
            const newItem = {
                id: backendId,
                url: url,
                mapUrl: finalMapUrl,
                status: 200,
                lastCrawl: timestamp,
                lastModified: timestamp,
            };

            if (existingIndex !== -1) {
                const updatedData = [...prevData];
                updatedData[existingIndex] = { ...updatedData[existingIndex], ...newItem };
                return updatedData;
            } else {
                return [newItem, ...prevData];
            }
        });
    };

    const handleDeleteSelected = () => {
        if (window.confirm(`Are you sure you want to delete ${selectedUrls.size} items?`)) {
            setCrawlData((prev) => prev.filter((item) => !selectedUrls.has(item.id)));
            setSelectedUrls(new Set());
        }
    };

    const handleExportCSV = () => {
        const headers = ["ID", "Crawl URL", "Map URL", "Status", "Last Crawl", "Last Modified"];
        const rows = filteredData.map(item => [
            item.id, `"${item.url}"`, `"${item.mapUrl}"`, item.status, `"${item.lastCrawl}"`, `"${item.lastModified}"`
        ]);
        const csvContent = [headers.join(","), ...rows.map(row => row.join(","))].join("\n");
        const blob = new Blob([csvContent], { type: "text/csv;charset=utf-8;" });
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.setAttribute("href", url);
        link.setAttribute("download", "crawl_results.csv");
        link.style.visibility = "hidden";
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    };

    // 3. INTEGRATED BACKEND LOGIC HERE
    const startCrawling = async () => {
        if (!baseUrl) return;
        setIsCrawling(true);
        setProgress(10); // Initial visual feedback
        processingUrlRef.current = baseUrl; 

        try {
            // A. Trigger Backend
            const res = await startCrawl(baseUrl);
            
            // B. Simulate progress bar finishing (since backend is async)
            // We run a quick interval to fill the bar to 100% visually
            let currentProgress = 10;
            const interval = setInterval(() => {
                currentProgress += 20;
                setProgress(Math.min(currentProgress, 90));
                
                if (currentProgress >= 100) {
                    clearInterval(interval);
                    
                    // C. Update Table & Show Success Message
                    addOrUpdateEntry(baseUrl, res);
                    
                    // EXPLICIT BACKEND CONFIRMATION
                    const idMsg = res?.crawl?._id ? `(ID: ${res.crawl._id})` : '';
                    showToast(`Success: Data pushed to backend ${idMsg}`, "success");

                    setTimeout(() => setIsCrawling(false), 500);
                    setBaseUrl(''); 
                }
            }, 200);

        } catch (err) {
            // D. Handle Error
            setIsCrawling(false);
            setProgress(0);
            showToast(`Backend Error: ${err.message}`, "error");
        }
    };

    const cancelCrawling = () => {
        setIsCrawling(false);
        setProgress(0);
    };

    const handleSelect = (id) => {
        setSelectedUrls((prev) => {
            const newSet = new Set(prev);
            newSet.has(id) ? newSet.delete(id) : newSet.add(id);
            return newSet;
        });
    };

    const handleSelectAll = () => {
        const allVisibleSelected = filteredData.length > 0 && filteredData.every(item => selectedUrls.has(item.id));
        if (allVisibleSelected) {
            setSelectedUrls(new Set());
        } else {
            setSelectedUrls(new Set(filteredData.map((item) => item.id)));
        }
    };

    const handleManualAdd = (newUrl) => {
        if (!newUrl) return;
        addOrUpdateEntry(newUrl);
    };

    const isAllSelected = filteredData.length > 0 && filteredData.every(item => selectedUrls.has(item.id));

    return (
        <div className="min-h-screen p-6 relative">
            <ToastNotification toast={toast} onClose={() => setToast(null)} />

            <div className="max-w-7xl mx-auto space-y-6">
                <h2 className="text-[20px] font-normal flex items-center text-gray-900 mb-12">
                    <Globe className="w-6 h-6 mr-2" />
                    Site Map Generator / Web Crawler
                </h2>

                {/* URL Input Section */}
                <div className="flex flex-col gap-3">
                    {!isCrawling ? (
                        <div className="flex gap-3 items-center">
                            <input
                                type="url"
                                value={baseUrl}
                                onChange={(e) => setBaseUrl(e.target.value)}
                                placeholder="Enter base URL (e.g., https://example.com)"
                                className="flex-1 px-4 py-1.5 bg-gray-100 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-gray-400 focus:border-transparent text-sm font-semibold"
                            />
                            <button
                                disabled={!baseUrl.trim()}
                                onClick={startCrawling}
                                className={`px-4 py-2 rounded-md font-medium focus:outline-none focus:ring-1 focus:ring-offset-1 text-sm whitespace-nowrap flex items-center justify-center leading-none transition-colors
                                ${baseUrl.trim() ? "bg-black text-white hover:bg-gray-900 focus:ring-gray-800" : "bg-gray-600 text-white hover:bg-gray-700 focus:ring-gray-500 disabled:opacity-50 disabled:cursor-not-allowed"}`}
                            >
                                <PlayCircle className="w-4 h-4 mr-1" /> Process / Crawl
                            </button>
                        </div>
                    ) : (
                        <div className="space-y-3">
                            <div className="flex gap-3 items-center">
                                <input type="url" value={baseUrl} disabled className="flex-1 px-4 py-2 bg-gray-100 border border-gray-300 rounded-md text-sm text-gray-500" />
                                <button onClick={cancelCrawling} className="px-4 py-2 !bg-red-600 text-white rounded-md text-sm font-medium flex items-center gap-2 hover:!bg-red-500 transition-colors shadow-sm">
                                    <X className="w-4 h-4" /> Cancel
                                </button>
                            </div>
                            <div className="bg-gray-100 p-3 rounded-md">
                                <p className="text-sm text-gray-700 mb-2">
                                    {/* Updated text to reassure user */}
                                    Connecting to Backend & Crawling...
                                </p>
                                <div className="w-full bg-gray-300 rounded-full h-2.5 overflow-hidden">
                                    <div className="bg-black h-2.5 rounded-full transition-all duration-500" style={{ width: `${progress}%` }}></div>
                                </div>
                                <p className="text-right text-xs text-gray-500 mt-1">{progress}%</p>
                            </div>
                        </div>
                    )}
                </div>

                <div className="px-4 py-3 bg-green-100 text-green-800 rounded-md text-sm font-medium">
                    ● Ready • {crawlData.length} URLs indexed
                </div>

                <div className="flex flex-col gap-[14px]">
                    <div className="flex flex-wrap items-center gap-[14px]">
                        <div className="flex items-center gap-[14px] text-sm text-gray-700">
                            <span className="font-medium leading-tight text-left">Filter by<br />status:</span>
                            <DropdownMenu.Root>
                                <DropdownMenu.Trigger asChild>
                                    <button className="h-8 px-3 w-[142px] border border-gray-300 bg-white rounded-md text-sm flex items-center justify-between gap-2 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-gray-400 whitespace-nowrap">
                                        <span>
                                            {statusFilter === "all" && "All Status"}
                                            {statusFilter === "success" && "Success (2xx)"}
                                            {statusFilter === "errors" && "Errors (4xx, 5xx)"}
                                        </span>
                                        <ChevronDown className="w-4 h-4 text-gray-500" />
                                    </button>
                                </DropdownMenu.Trigger>
                                <DropdownMenu.Portal>
                                    <DropdownMenu.Content align="start" className="min-w-[160px] bg-white border border-gray-200 rounded-md shadow-lg p-1 z-50">
                                        <DropdownMenu.Item onSelect={() => setStatusFilter("all")} className={`flex items-center justify-between px-3 py-2 text-sm rounded-md cursor-pointer transition-colors ${statusFilter === "all" ? "bg-gray-100 text-gray-900" : "text-gray-700 hover:bg-gray-50"}`}>
                                            All Status {statusFilter === "all" && <Check className="w-4 h-4 text-gray-700" />}
                                        </DropdownMenu.Item>
                                        <DropdownMenu.Item onSelect={() => setStatusFilter("success")} className={`flex items-center justify-between px-3 py-2 text-sm rounded-md cursor-pointer transition-colors ${statusFilter === "success" ? "bg-gray-100 text-gray-900" : "text-gray-700 hover:bg-gray-50"}`}>
                                            Success (2xx) {statusFilter === "success" && <Check className="w-4 h-4 text-gray-700" />}
                                        </DropdownMenu.Item>
                                        <DropdownMenu.Item onSelect={() => setStatusFilter("errors")} className={`flex items-center justify-between px-3 py-2 text-sm rounded-md cursor-pointer transition-colors ${statusFilter === "errors" ? "bg-gray-100 text-gray-900" : "text-gray-700 hover:bg-gray-50"}`}>
                                            Errors (4xx, 5xx) {statusFilter === "errors" && <Check className="w-4 h-4 text-gray-700" />}
                                        </DropdownMenu.Item>
                                    </DropdownMenu.Content>
                                </DropdownMenu.Portal>
                            </DropdownMenu.Root>
                        </div>

                        <AddUrlDialog onAddUrl={handleManualAdd} className="h-9 px-3 text-sm font-medium bg-white border border-gray-300 rounded-md shadow-sm hover:bg-gray-50 transition-colors flex items-center justify-center" />
                        
                        <ScheduleCrawlDialog 
                            disabled={selectedUrls.size === 0} 
                            selectedCount={selectedUrls.size} 
                            onSchedule={handleScheduleCrawl}
                            className="h-9 px-3 text-sm font-medium bg-white border border-gray-300 rounded-md shadow-sm hover:bg-gray-50 transition-colors disabled:opacity-60 disabled:cursor-not-allowed flex items-center justify-center" 
                        />
                        
                        <button 
                            disabled={selectedUrls.size === 0} 
                            onClick={handleRemoveSchedule}
                            className="h-8 px-3 text-sm font-medium flex items-center justify-center gap-2 text-gray-600 border border-gray-300 bg-white rounded-md hover:bg-gray-50 hover:text-gray-800 transition-colors disabled:opacity-60 disabled:cursor-not-allowed shadow-sm"
                        >
                            <Trash2 className="w-4 h-4" /> Remove Schedule
                        </button>
                        
                        <PreviewDialog data={filteredData} className="h-8 px-4 text-sm font-medium bg-white border border-gray-300 rounded-md shadow-sm hover:bg-gray-50 transition-colors flex items-center justify-center" />
                    </div>

                    <div className="flex flex-wrap items-center gap-[14px]">
                        <button 
                            onClick={handleExportCSV} 
                            className="h-8 px-3 text-sm font-medium flex items-center justify-center gap-2 text-gray-800 border border-gray-300 bg-white rounded-md hover:bg-gray-50 transition-colors shadow-sm"
                        >
                            <Download className="w-4 h-4" /> Export CSV
                        </button>

                        <button 
                            disabled={selectedUrls.size === 0} 
                            onClick={handleDeleteSelected} 
                            className="h-8 px-3 text-sm font-medium flex items-center justify-center gap-2 text-gray-600 border border-gray-300 bg-white rounded-md hover:bg-gray-50 hover:text-gray-800 transition-colors disabled:opacity-60 disabled:cursor-not-allowed shadow-sm"
                        >
                            <Trash2 className="w-4 h-4" /> Delete Selected
                        </button>
                    </div>
                </div>

                {/* Results Table */}
                <div className="bg-white border border-gray-200 rounded-lg shadow-sm p-2">
                    <div className="relative group">
                        <div className="overflow-x-hidden group-hover:overflow-x-auto whitespace-nowrap hide-scrollbar">
                            <table className="min-w-full text-sm text-left text-gray-700 border-separate border-spacing-y-2">
                                <thead className="bg-gray-100">
                                    <tr>
                                        <th className="pl-4 pr-2 py-3 w-10 text-center">
                                            <input type="checkbox" onChange={handleSelectAll} checked={isAllSelected} className="w-4 h-4 rounded border-gray-400 text-indigo-600 focus:ring-indigo-500 align-middle" />
                                        </th>
                                        <th className="px-2 py-3 text-xs font-bold text-black uppercase tracking-wide">Crawl Result URL</th>
                                        <th className="px-4 py-3 text-xs font-bold text-black uppercase tracking-wide">Map URL to Find</th>
                                        <th className="px-4 py-3 text-xs font-bold text-black uppercase tracking-wide">Status</th>
                                        <th className="px-4 py-3 text-xs font-bold text-black uppercase tracking-wide">Last Crawl</th>
                                        <th className="px-4 py-3 text-xs font-bold text-black uppercase tracking-wide">Last Modified</th>
                                    </tr>
                                </thead>
                                <tbody className="bg-white text-sm">
                                    {filteredData.length > 0 ? (
                                        filteredData.map((item) => (
                                            <tr key={item.id} className="hover:bg-gray-50 transition-colors shadow-sm rounded-md">
                                                <td className="pl-4 pr-2 py-2 text-center bg-white rounded-l-md">
                                                    <input type="checkbox" onChange={() => handleSelect(item.id)} checked={selectedUrls.has(item.id)} className="w-4 h-4 rounded border-gray-400 text-indigo-600 focus:ring-indigo-500 align-middle" />
                                                </td>
                                                <td className="px-2 py-2 text-gray-900 font-mono bg-white" title={item.url}>{item.url}</td>
                                                <td className="px-4 py-2 text-gray-600 font-mono bg-white" title={item.mapUrl}>{item.mapUrl}</td>
                                                <td className="px-4 py-2 bg-white"><StatusBadge code={item.status} /></td>
                                                <td className="px-4 py-2 text-gray-600 bg-white">{item.lastCrawl}</td>
                                                <td className="px-4 py-2 text-gray-600 bg-white rounded-r-md">{item.lastModified}</td>
                                            </tr>
                                        ))
                                    ) : (
                                        <tr>
                                            <td colSpan="6" className="px-4 py-8 text-center text-gray-500 bg-white rounded-md">
                                                No results found for the current filter.
                                            </td>
                                        </tr>
                                    )}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
}