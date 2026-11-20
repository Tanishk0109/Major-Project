import React, { useRef, useState, DragEvent, ChangeEvent } from 'react';
import { Upload, FileText, X, AlertCircle } from 'lucide-react';

interface DropZoneProps {
  onFileSelect: (file: File) => void;
  selectedFile: File | null;
  onClear: () => void;
  disabled?: boolean;
  maxSizeBytes?: number;
  label?: string;
  acceptedFormats?: string;
}

const DEFAULT_MAX_SIZE = 10 * 1024 * 1024; // 10 MB

const DENIED_EXTENSIONS = new Set([
  '.exe', '.dll', '.bat', '.cmd', '.sh', '.com', '.msi',
  '.scr', '.pif', '.vbs', '.wsf', '.ps1', '.sys', '.drv',
]);

export const DropZone: React.FC<DropZoneProps> = ({
  onFileSelect,
  selectedFile,
  onClear,
  disabled = false,
  maxSizeBytes = DEFAULT_MAX_SIZE,
  label = 'Upload Academic Credential (PDF, DOCX, Image, or Text)',
  acceptedFormats = '.pdf,.docx,.doc,.png,.jpg,.jpeg,.tiff,.bmp,.gif,.txt,.md,.csv',
}) => {
  const [isDragOver, setIsDragOver] = useState(false);
  const [clientError, setClientError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const formatFileSize = (bytes: number): string => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  const getFileExtension = (name: string): string => {
    const dot = name.lastIndexOf('.');
    return dot >= 0 ? name.substring(dot).toLowerCase() : '';
  };

  const validateAndPass = (file: File) => {
    setClientError(null);

    const ext = getFileExtension(file.name);
    if (DENIED_EXTENSIONS.has(ext)) {
      setClientError(`Executable files (${ext}) are not allowed. Please upload a document, image, or text file.`);
      return;
    }

    if (file.size > maxSizeBytes) {
      setClientError(
        `File is too large (${formatFileSize(file.size)}). Maximum allowed size is ${formatFileSize(maxSizeBytes)}.`
      );
      return;
    }

    if (file.size === 0) {
      setClientError('The selected file is empty (0 bytes).');
      return;
    }

    onFileSelect(file);
  };

  const handleDragOver = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    if (!disabled) setIsDragOver(true);
  };

  const handleDragLeave = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragOver(false);
  };

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragOver(false);
    if (disabled) return;

    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      validateAndPass(e.dataTransfer.files[0]);
    }
  };

  const handleInputChange = (e: ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      validateAndPass(e.target.files[0]);
    }
  };

  return (
    <div className="w-full space-y-3">
      {selectedFile ? (
        <div className="flex items-center justify-between p-4 bg-slate-900 border border-slate-700/80 rounded-xl">
          <div className="flex items-center gap-3.5 min-w-0">
            <div className="w-10 h-10 rounded-lg bg-blue-500/10 border border-blue-500/20 flex items-center justify-center flex-shrink-0 text-blue-400">
              <FileText className="w-5 h-5" />
            </div>
            <div className="min-w-0">
              <p className="text-sm font-medium text-slate-100 truncate">{selectedFile.name}</p>
              <p className="text-xs text-slate-400">
                {formatFileSize(selectedFile.size)} • {getFileExtension(selectedFile.name).replace('.', '').toUpperCase() || 'Document'}
              </p>
            </div>
          </div>
          {!disabled && (
            <button
              type="button"
              onClick={() => {
                setClientError(null);
                onClear();
                if (inputRef.current) inputRef.current.value = '';
              }}
              className="p-1.5 text-slate-400 hover:text-rose-400 hover:bg-slate-800 rounded-lg transition-colors ml-3"
              title="Remove file"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>
      ) : (
        <div
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          onClick={() => !disabled && inputRef.current?.click()}
          className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-all ${
            isDragOver
              ? 'border-blue-500 bg-blue-500/5'
              : 'border-slate-800 hover:border-slate-700 bg-slate-900/40 hover:bg-slate-900/70'
          } ${disabled ? 'opacity-50 cursor-not-allowed' : ''}`}
        >
          <input
            ref={inputRef}
            type="file"
            accept={acceptedFormats}
            className="hidden"
            onChange={handleInputChange}
            disabled={disabled}
          />
          <div className="w-12 h-12 mx-auto mb-3 rounded-full bg-blue-500/10 border border-blue-500/20 flex items-center justify-center text-blue-400">
            <Upload className="w-6 h-6" />
          </div>
          <p className="text-sm font-medium text-slate-200">{label}</p>
          <p className="text-xs text-slate-400 mt-1">
            Drag and drop your file here, or <span className="text-blue-400 underline">browse files</span>
          </p>
          <p className="text-[11px] text-slate-500 mt-2">Maximum file size: 10 MB • PDF, DOCX, images, and text files supported</p>
        </div>
      )}

      {clientError && (
        <div className="flex items-center gap-2 p-3 text-xs text-rose-300 bg-rose-950/40 border border-rose-800/60 rounded-lg">
          <AlertCircle className="w-4 h-4 flex-shrink-0 text-rose-400" />
          <span>{clientError}</span>
        </div>
      )}
    </div>
  );
};
