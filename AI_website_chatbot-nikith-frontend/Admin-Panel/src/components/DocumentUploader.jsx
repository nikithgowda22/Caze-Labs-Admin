import React, { useState, useRef } from "react";
import { UploadCloud, X, CheckCircle2, Clock, Server, AlertCircle } from "lucide-react";
// 1. Importing the backend API calls
import { uploadFile, uploadByPath } from "../api"; 

export function DocumentUploader() {
  const [files, setFiles] = useState([]);
  const [processing, setProcessing] = useState(false);
  
  // State for the specific "Server Path" feature from Code #1
  const [serverPathStatus, setServerPathStatus] = useState("");
  
  const inputRef = useRef(null);

  // SAMPLE local path from Code #1
  const sampleLocalPath = "C:\\Users\\Varsha\\Downloads\\AI_website_chatbot-backend\\Backend\\test_uploads\\pc.jpg";

  // --- Handle File Selection (Drag & Drop or Click) ---
  const handleFileChange = (e) => {
    if (!e.target.files) return;
    addFiles(Array.from(e.target.files));
    e.target.value = "";
  };

  const handleDrop = (e) => {
    e.preventDefault();
    addFiles(Array.from(e.dataTransfer.files));
  };

  const addFiles = (newFiles) => {
    const formattedFiles = newFiles
      // Filter if you only want PDFs/Images. Code #1 accepted images, Code #2 only PDF. 
      // I have allowed both here based on Code #1's logic.
      .filter((file) => file.type === "application/pdf" || file.type.startsWith("image/"))
      .map((file) => ({
        file, // The actual File object for the backend
        name: file.name,
        size: (file.size / (1024 * 1024)).toFixed(2) + " MB",
        status: "Uploaded", // Initial status
        response: null, // To store backend response
      }));

    setFiles((prev) => [...prev, ...formattedFiles]);
  };

  const handleDragOver = (e) => e.preventDefault();

  const handleDelete = (index) => {
    const updated = [...files];
    updated.splice(index, 1);
    setFiles(updated);
  };

  // --- LOGIC 1: Handle Batch Upload (The "Process Pipeline") ---
  const handleProcess = async () => {
    if (files.length === 0) return;
    setProcessing(true);
    setServerPathStatus(""); // Clear other status

    // Create a copy of the state to modify
    const currentFiles = [...files];

    // Loop through files and upload one by one (or you could use Promise.all)
    for (let i = 0; i < currentFiles.length; i++) {
      // Only process files that haven't been completed yet
      if (currentFiles[i].status === "Uploaded" || currentFiles[i].status === "Failed") {
        
        // Update UI to show processing
        currentFiles[i].status = "Processing";
        setFiles([...currentFiles]);

        try {
          // --- BACKEND CALL FROM CODE #1 ---
          const res = await uploadFile(currentFiles[i].file);
          
          // On Success
          currentFiles[i].status = "Complete";
          currentFiles[i].response = JSON.stringify(res);
        } catch (err) {
          // On Failure
          currentFiles[i].status = "Failed";
          currentFiles[i].response = err.message;
        }

        // Update UI after this specific file is done
        setFiles([...currentFiles]);
      }
    }

    setProcessing(false);
  };

  // --- LOGIC 2: Handle Server Path Upload (From Code #1) ---
  const handleUploadByPath = async () => {
    setProcessing(true);
    setServerPathStatus("Sending server path...");
    try {
      const res = await uploadByPath(sampleLocalPath);
      setServerPathStatus("Success: " + JSON.stringify(res));
    } catch (err) {
      setServerPathStatus("Failed: " + err.message);
    } finally {
      setProcessing(false);
    }
  };

  // --- Derived states ---
  const hasPendingFiles = files.some((f) => f.status === "Uploaded" || f.status === "Failed");
  const allComplete = files.length > 0 && !hasPendingFiles;
  const processButtonDisabled = files.length === 0 || processing || allComplete;
  const pendingCount = files.filter((f) => f.status === "Uploaded").length;

  return (
    <div className="bg-white p-6 rounded-lg border border-gray-200 shadow-sm">
      <h2 className="text-lg font-semibold flex items-center text-gray-800">
        <UploadCloud className="w-5 h-5 mr-2 text-indigo-600" />
        Upload Documents
      </h2>

      {/* --- Upload Area --- */}
      <div
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        className="mt-4 flex flex-col items-center justify-center w-full p-8 border-2 border-dashed border-gray-300 rounded-lg text-center cursor-pointer hover:border-indigo-500 hover:bg-gray-50 relative"
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,image/*"
          multiple
          onChange={handleFileChange}
          className="absolute inset-0 opacity-0 cursor-pointer"
        />
        <UploadCloud className="w-10 h-10 text-gray-400" />
        <p className="mt-2 font-semibold text-gray-700">
          Drag and drop files here, or click
        </p>
        <p className="text-xs text-gray-500">
          PDFs and Images supported
        </p>
      </div>

      {/* --- Controls Area --- */}
      <div className="mt-4 bg-gray-50 rounded-md p-4 text-center border border-gray-200">
        
        {/* Info Text */}
        {files.length > 0 && (
          <p className="font-medium text-gray-700 mb-3">
            {`${pendingCount} file${pendingCount !== 1 ? "s" : ""} ready to upload`}
          </p>
        )}

        <div className="flex flex-col gap-2">
            {/* Button 1: Upload Selected Files */}
            <button
                onClick={handleProcess}
                disabled={processButtonDisabled}
                className={`w-full px-5 py-2 rounded-md font-semibold text-white transition flex justify-center items-center ${
                processButtonDisabled
                    ? "bg-gray-300 cursor-not-allowed"
                    : "bg-indigo-600 hover:bg-indigo-700"
                }`}
            >
                {processing && hasPendingFiles ? "Uploading..." : "Upload Selected Files"}
            </button>

            {/* Button 2: Use Sample Server Path (From Code #1) */}
            <div className="mt-2 pt-2 border-t border-gray-200">
                <p className="text-xs text-gray-500 mb-2">Dev Tools</p>
                <button
                    onClick={handleUploadByPath}
                    disabled={processing}
                    className="w-full px-4 py-2 bg-gray-600 hover:bg-gray-700 text-white rounded-md text-sm flex items-center justify-center gap-2"
                >
                    <Server className="w-4 h-4" />
                    Use sample server path
                </button>
                {/* Server Path Status Message */}
                {serverPathStatus && (
                    <div className="mt-2 text-xs p-2 bg-white border rounded text-left overflow-hidden text-ellipsis">
                        <span className="font-bold">Result:</span> {serverPathStatus}
                    </div>
                )}
            </div>
        </div>
      </div>


      {/* --- File List --- */}
      {files.length > 0 && (
        <>
          {/* Stats Header */}
          <div className="mt-4 grid grid-cols-3 gap-3 text-center">
            <div className="p-2 rounded-md bg-gray-100">
              <p className="text-lg font-bold text-gray-700">{files.length}</p>
              <p className="text-xs text-gray-500">Total</p>
            </div>
            <div className="p-2 rounded-md bg-green-100">
              <p className="text-lg font-bold text-green-700">
                {files.filter((f) => f.status === "Complete").length}
              </p>
              <p className="text-xs text-green-700">Done</p>
            </div>
            <div className="p-2 rounded-md bg-red-100">
              <p className="text-lg font-bold text-red-700">
                {files.filter((f) => f.status === "Failed").length}
              </p>
              <p className="text-xs text-red-700">Failed</p>
            </div>
          </div>

          {/* List Items */}
          <div className="mt-4 space-y-2">
            {files.map((file, i) => (
              <div
                key={i}
                className="flex flex-col border rounded-md bg-gray-50 p-3"
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-3">
                    {/* Status Icons */}
                    {file.status === "Complete" ? (
                      <CheckCircle2 className="text-green-600 w-5 h-5" />
                    ) : file.status === "Failed" ? (
                        <AlertCircle className="text-red-600 w-5 h-5" />
                    ) : file.status === "Processing" ? (
                      <Clock className="text-yellow-500 w-5 h-5 animate-pulse" />
                    ) : (
                      <UploadCloud className="text-blue-500 w-5 h-5" />
                    )}
                    
                    <div className="overflow-hidden">
                      <p className="text-sm font-medium text-gray-800 truncate max-w-[200px]" title={file.name}>
                        {file.name}
                      </p>
                      <p className="text-xs text-gray-500">{file.size}</p>
                    </div>
                  </div>

                  <div className="flex items-center space-x-2">
                    <span
                      className={`text-xs font-semibold px-2 py-1 rounded-full ${
                        file.status === "Complete"
                          ? "bg-green-100 text-green-700"
                          : file.status === "Failed"
                          ? "bg-red-100 text-red-700"
                          : file.status === "Processing"
                          ? "bg-yellow-100 text-yellow-700"
                          : "bg-blue-100 text-blue-700"
                      }`}
                    >
                      {file.status}
                    </span>
                    <button
                      onClick={() => handleDelete(i)}
                      className="text-gray-400 hover:text-red-500"
                      title="Remove file"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  </div>
                </div>
                
                {/* Show Backend Response if available */}
                {file.response && (
                    <div className="mt-2 text-[10px] text-gray-500 bg-white p-1 border rounded">
                        Response: {file.response.substring(0, 100)}...
                    </div>
                )}
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}