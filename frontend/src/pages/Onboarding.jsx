import React, { useState, useEffect, useRef, useCallback } from 'react';
import { motion } from 'framer-motion';
import {
  Users,
  Upload,
  CheckCircle,
  AlertTriangle,
  Clock,
  FileText,
  Shield,
  Building,
  Phone,
  Mail,
  ChevronRight,
  Search,
  X,
  File,
  Image,
  FileSpreadsheet
} from 'lucide-react';
import { processOnboarding, getOnboardingStatus } from '../services/api';

// File type icons mapping
const getFileIcon = (fileType) => {
  if (fileType.startsWith('image/')) return Image;
  if (fileType.includes('spreadsheet') || fileType.includes('excel') || fileType.includes('csv')) return FileSpreadsheet;
  if (fileType.includes('pdf')) return FileText;
  return File;
};

// Format file size
const formatFileSize = (bytes) => {
  if (bytes === 0) return '0 Bytes';
  const k = 1024;
  const sizes = ['Bytes', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
};

function PartnerCard({ partner, onSelect }) {
  const statusColors = {
    active: 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30',
    pending_review: 'bg-amber-500/20 text-amber-400 border-amber-500/30',
    inactive: 'bg-slate-500/20 text-slate-400 border-slate-500/30'
  };

  const statusIcons = {
    active: CheckCircle,
    pending_review: Clock,
    inactive: AlertTriangle
  };

  const StatusIcon = statusIcons[partner.status] || Clock;

  return (
    <motion.div
      whileHover={{ scale: 1.02 }}
      onClick={() => onSelect(partner)}
      className="glass rounded-xl p-5 cursor-pointer card-hover"
    >
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-cyan-500/20 to-blue-500/20 flex items-center justify-center border border-cyan-500/30">
            <Building className="w-6 h-6 text-cyan-400" />
          </div>
          <div>
            <h3 className="font-semibold text-white">{partner.company_name}</h3>
            <p className="text-sm text-slate-400">{partner.partner_id}</p>
          </div>
        </div>
        <div className={`px-3 py-1 rounded-full text-xs font-medium border ${statusColors[partner.status]}`}>
          <StatusIcon className="w-3 h-3 inline mr-1" />
          {partner.status.replace('_', ' ')}
        </div>
      </div>

      <div className="space-y-2 mb-4">
        <div className="flex items-center gap-2 text-sm text-slate-400">
          <Mail className="w-4 h-4" />
          {partner.contact_email}
        </div>
        <div className="flex items-center gap-2 text-sm text-slate-400">
          <Shield className="w-4 h-4" />
          DOT: {partner.compliance?.dot_number || 'Pending'}
        </div>
      </div>

      {/* Progress Bar */}
      <div className="space-y-2">
        <div className="flex justify-between text-sm">
          <span className="text-slate-400">Onboarding Progress</span>
          <span className="text-cyan-400 font-medium">{partner.onboarding_progress}%</span>
        </div>
        <div className="h-2 bg-slate-700 rounded-full overflow-hidden">
          <motion.div
            initial={{ width: 0 }}
            animate={{ width: `${partner.onboarding_progress}%` }}
            transition={{ duration: 1, ease: 'easeOut' }}
            className="h-full bg-gradient-to-r from-cyan-500 to-blue-500 rounded-full"
          />
        </div>
      </div>
    </motion.div>
  );
}

// Document Upload Component with Drag & Drop
function DocumentUpload({ files, setFiles, onFileClassify }) {
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef(null);
  const dropZoneRef = useRef(null);

  // Allowed file types
  const allowedTypes = [
    'application/pdf',
    'image/jpeg',
    'image/png',
    'image/gif',
    'application/msword',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'application/vnd.ms-excel',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    'text/csv'
  ];

  const handleDragEnter = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    // Only set dragging to false if we're leaving the drop zone entirely
    if (dropZoneRef.current && !dropZoneRef.current.contains(e.relatedTarget)) {
      setIsDragging(false);
    }
  }, []);

  const handleDragOver = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  }, []);

  const processFiles = useCallback((fileList) => {
    const newFiles = [];
    
    for (let i = 0; i < fileList.length; i++) {
      const file = fileList[i];
      
      // Validate file type
      if (!allowedTypes.includes(file.type) && !file.name.match(/\.(pdf|doc|docx|xls|xlsx|csv|jpg|jpeg|png|gif)$/i)) {
        console.warn(`File type not allowed: ${file.type}`);
        continue;
      }

      // Validate file size (max 10MB)
      if (file.size > 10 * 1024 * 1024) {
        console.warn(`File too large: ${file.name}`);
        continue;
      }

      // Create file object with metadata
      const fileObj = {
        id: `file-${Date.now()}-${i}`,
        file: file,
        name: file.name,
        size: file.size,
        type: file.type || 'application/octet-stream',
        status: 'pending', // pending, uploading, classified, error
        classification: null,
        confidence: null,
        uploadProgress: 0,
        preview: null
      };

      // Create preview for images
      if (file.type.startsWith('image/')) {
        const reader = new FileReader();
        reader.onload = (e) => {
          setFiles(prev => prev.map(f => 
            f.id === fileObj.id ? { ...f, preview: e.target.result } : f
          ));
        };
        reader.readAsDataURL(file);
      }

      newFiles.push(fileObj);
    }

    if (newFiles.length > 0) {
      setFiles(prev => [...prev, ...newFiles]);
      
      // Auto-classify documents
      newFiles.forEach(fileObj => {
        classifyDocument(fileObj);
      });
    }
  }, [setFiles]);

  const classifyDocument = async (fileObj) => {
    // Update status to uploading
    setFiles(prev => prev.map(f => 
      f.id === fileObj.id ? { ...f, status: 'uploading', uploadProgress: 30 } : f
    ));

    // Simulate classification based on filename
    setTimeout(() => {
      setFiles(prev => prev.map(f => 
        f.id === fileObj.id ? { ...f, uploadProgress: 60 } : f
      ));
    }, 300);

    setTimeout(() => {
      const fileName = fileObj.name.toLowerCase();
      let classification = 'Unknown';
      let confidence = 0.75;

      // Simple rule-based classification based on filename
      if (fileName.includes('w9') || fileName.includes('w-9') || fileName.includes('tax')) {
        classification = 'W9';
        confidence = 0.92;
      } else if (fileName.includes('insurance') || fileName.includes('coi') || fileName.includes('certificate')) {
        classification = 'Certificate of Insurance';
        confidence = 0.88;
      } else if (fileName.includes('authority') || fileName.includes('mc') || fileName.includes('dot') || fileName.includes('operating')) {
        classification = 'Operating Authority';
        confidence = 0.85;
      } else if (fileName.includes('license') || fileName.includes('cdl') || fileName.includes('driver')) {
        classification = 'Driver License';
        confidence = 0.90;
      } else if (fileName.includes('safety') || fileName.includes('inspection') || fileName.includes('record')) {
        classification = 'Safety Record';
        confidence = 0.82;
      } else if (fileName.includes('contract') || fileName.includes('agreement') || fileName.includes('service')) {
        classification = 'Contract';
        confidence = 0.87;
      }

      setFiles(prev => prev.map(f => 
        f.id === fileObj.id ? { 
          ...f, 
          status: 'classified', 
          classification,
          confidence,
          uploadProgress: 100 
        } : f
      ));

      if (onFileClassify) {
        onFileClassify({
          ...fileObj,
          classification,
          confidence
        });
      }
    }, 800);
  };

  const handleDrop = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);

    const { files: droppedFiles } = e.dataTransfer;
    if (droppedFiles && droppedFiles.length > 0) {
      processFiles(droppedFiles);
    }
  }, [processFiles]);

  const handleFileInput = useCallback((e) => {
    const { files: selectedFiles } = e.target;
    if (selectedFiles && selectedFiles.length > 0) {
      processFiles(selectedFiles);
    }
    // Reset input so same file can be selected again
    e.target.value = '';
  }, [processFiles]);

  const handleClick = () => {
    fileInputRef.current?.click();
  };

  const removeFile = (fileId) => {
    setFiles(prev => prev.filter(f => f.id !== fileId));
  };

  return (
    <div className="space-y-4">
      <label className="block text-sm font-medium text-slate-300 mb-2">Documents</label>
      
      {/* Drop Zone */}
      <div
        ref={dropZoneRef}
        onClick={handleClick}
        onDragEnter={handleDragEnter}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        className={`
          relative border-2 border-dashed rounded-xl p-8 text-center cursor-pointer
          transition-all duration-200 ease-in-out
          ${isDragging 
            ? 'border-cyan-500 bg-cyan-500/10 scale-[1.02]' 
            : 'border-slate-600 hover:border-cyan-500/50 hover:bg-white/5'
          }
        `}
      >
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".pdf,.doc,.docx,.xls,.xlsx,.csv,.jpg,.jpeg,.png,.gif"
          onChange={handleFileInput}
          className="hidden"
        />
        
        <motion.div
          animate={isDragging ? { scale: 1.1 } : { scale: 1 }}
          transition={{ duration: 0.2 }}
        >
          <Upload className={`w-12 h-12 mx-auto mb-4 ${isDragging ? 'text-cyan-400' : 'text-slate-500'}`} />
        </motion.div>
        
        <p className={`mb-2 ${isDragging ? 'text-cyan-400' : 'text-slate-400'}`}>
          {isDragging ? 'Drop files here...' : 'Drag and drop files here, or click to browse'}
        </p>
        <p className="text-sm text-slate-500">
          Supports: W9, Certificate of Insurance, Operating Authority, CDL, Safety Records
        </p>
        <p className="text-xs text-slate-600 mt-2">
          PDF, DOC, DOCX, XLS, XLSX, CSV, JPG, PNG (Max 10MB each)
        </p>
      </div>

      {/* File List */}
      {files.length > 0 && (
        <div className="space-y-2 mt-4">
          <p className="text-sm font-medium text-slate-300">Uploaded Documents ({files.length})</p>
          <div className="space-y-2 max-h-60 overflow-y-auto">
            {files.map((fileObj) => {
              const FileIcon = getFileIcon(fileObj.type);
              return (
                <motion.div
                  key={fileObj.id}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -10 }}
                  className="flex items-center justify-between bg-white/5 rounded-lg p-3 border border-white/10"
                >
                  <div className="flex items-center gap-3 flex-1 min-w-0">
                    {/* File Preview or Icon */}
                    <div className="w-10 h-10 rounded-lg bg-slate-700 flex items-center justify-center flex-shrink-0 overflow-hidden">
                      {fileObj.preview ? (
                        <img src={fileObj.preview} alt="" className="w-full h-full object-cover" />
                      ) : (
                        <FileIcon className="w-5 h-5 text-cyan-400" />
                      )}
                    </div>
                    
                    {/* File Info */}
                    <div className="flex-1 min-w-0">
                      <p className="text-sm text-white truncate">{fileObj.name}</p>
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-slate-500">{formatFileSize(fileObj.size)}</span>
                        {fileObj.status === 'classified' && fileObj.classification && (
                          <>
                            <span className="text-xs text-slate-600">•</span>
                            <span className="text-xs text-cyan-400">{fileObj.classification}</span>
                            <span className="text-xs text-slate-500">
                              ({(fileObj.confidence * 100).toFixed(0)}%)
                            </span>
                          </>
                        )}
                      </div>
                      
                      {/* Progress Bar */}
                      {fileObj.status === 'uploading' && (
                        <div className="mt-1 h-1 bg-slate-700 rounded-full overflow-hidden">
                          <motion.div
                            initial={{ width: 0 }}
                            animate={{ width: `${fileObj.uploadProgress}%` }}
                            className="h-full bg-cyan-500 rounded-full"
                          />
                        </div>
                      )}
                    </div>
                  </div>

                  {/* Status & Actions */}
                  <div className="flex items-center gap-2 ml-2">
                    {fileObj.status === 'uploading' && (
                      <div className="w-5 h-5 border-2 border-cyan-500 border-t-transparent rounded-full animate-spin" />
                    )}
                    {fileObj.status === 'classified' && (
                      <CheckCircle className="w-5 h-5 text-emerald-400" />
                    )}
                    {fileObj.status === 'error' && (
                      <AlertTriangle className="w-5 h-5 text-rose-400" />
                    )}
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        removeFile(fileObj.id);
                      }}
                      className="p-1 hover:bg-white/10 rounded transition-colors"
                    >
                      <X className="w-4 h-4 text-slate-400 hover:text-rose-400" />
                    </button>
                  </div>
                </motion.div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}

function OnboardingForm({ onSubmit, isLoading }) {
  const [formData, setFormData] = useState({
    partner_id: `PTR-${Date.now().toString().slice(-6)}`,
    company_name: '',
    contact_email: '',
    contact_phone: '',
    business_type: 'carrier',
    dot_number: '',
    mc_number: ''
  });
  const [files, setFiles] = useState([]);

  const handleSubmit = (e) => {
    e.preventDefault();
    
    // Prepare documents array from files
    const documents = files.map(f => ({
      filename: f.name,
      type: f.classification || 'Unknown',
      size: f.size,
      confidence: f.confidence || 0,
      status: f.status === 'classified' ? 'pending_verification' : 'pending'
    }));

    onSubmit({
      ...formData,
      compliance: {
        dot_number: formData.dot_number,
        mc_number: formData.mc_number,
        fmcsa_status: 'pending',
        insurance_verified: false
      },
      documents: documents
    });
  };

  const handleFileClassify = (classifiedFile) => {
    console.log('File classified:', classifiedFile);
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-slate-300 mb-2">Company Name *</label>
          <input
            type="text"
            required
            value={formData.company_name}
            onChange={(e) => setFormData({ ...formData, company_name: e.target.value })}
            className="w-full"
            placeholder="Enter company name"
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-slate-300 mb-2">Business Type</label>
          <select
            value={formData.business_type}
            onChange={(e) => setFormData({ ...formData, business_type: e.target.value })}
            className="w-full"
          >
            <option value="carrier">Carrier</option>
            <option value="broker">Broker</option>
            <option value="shipper">Shipper</option>
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-slate-300 mb-2">Contact Email *</label>
          <input
            type="email"
            required
            value={formData.contact_email}
            onChange={(e) => setFormData({ ...formData, contact_email: e.target.value })}
            className="w-full"
            placeholder="contact@company.com"
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-slate-300 mb-2">Contact Phone</label>
          <input
            type="tel"
            value={formData.contact_phone}
            onChange={(e) => setFormData({ ...formData, contact_phone: e.target.value })}
            className="w-full"
            placeholder="(555) 123-4567"
          />
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-slate-300 mb-2">DOT Number</label>
          <input
            type="text"
            value={formData.dot_number}
            onChange={(e) => setFormData({ ...formData, dot_number: e.target.value })}
            className="w-full"
            placeholder="1234567"
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-slate-300 mb-2">MC Number</label>
          <input
            type="text"
            value={formData.mc_number}
            onChange={(e) => setFormData({ ...formData, mc_number: e.target.value })}
            className="w-full"
            placeholder="MC-123456"
          />
        </div>
      </div>

      {/* Document Upload Component */}
      <DocumentUpload 
        files={files} 
        setFiles={setFiles} 
        onFileClassify={handleFileClassify}
      />

      <button
        type="submit"
        disabled={isLoading}
        className="btn btn-primary w-full py-3"
      >
        {isLoading ? (
          <>
            <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" />
            Processing with AI...
          </>
        ) : (
          <>
            <Users className="w-5 h-5" />
            Start AI Onboarding
            {files.length > 0 && (
              <span className="ml-2 px-2 py-0.5 bg-white/20 rounded-full text-xs">
                {files.length} doc{files.length !== 1 ? 's' : ''}
              </span>
            )}
          </>
        )}
      </button>
    </form>
  );
}

function PartnerDetail({ partner, onClose }) {
  if (!partner) return null;

  return (
    <motion.div
      initial={{ opacity: 0, x: 20 }}
      animate={{ opacity: 1, x: 0 }}
      className="glass rounded-2xl p-6"
    >
      <div className="flex items-center justify-between mb-6">
        <h3 className="font-display font-semibold text-xl text-white">Partner Details</h3>
        <button onClick={onClose} className="text-slate-400 hover:text-white">×</button>
      </div>

      <div className="space-y-6">
        <div className="flex items-center gap-4">
          <div className="w-16 h-16 rounded-xl bg-gradient-to-br from-cyan-500/20 to-blue-500/20 flex items-center justify-center border border-cyan-500/30">
            <Building className="w-8 h-8 text-cyan-400" />
          </div>
          <div>
            <h4 className="font-semibold text-lg text-white">{partner.company_name}</h4>
            <p className="text-slate-400">{partner.partner_id}</p>
          </div>
        </div>

        {/* Compliance Status */}
        <div className="bg-white/5 rounded-xl p-4">
          <h5 className="font-medium text-white mb-3">Compliance Status</h5>
          <div className="grid grid-cols-2 gap-3">
            <div className="flex items-center gap-2">
              {partner.compliance?.dot_valid ? (
                <CheckCircle className="w-4 h-4 text-emerald-400" />
              ) : (
                <AlertTriangle className="w-4 h-4 text-amber-400" />
              )}
              <span className="text-sm text-slate-300">DOT Verified</span>
            </div>
            <div className="flex items-center gap-2">
              {partner.compliance?.mc_valid ? (
                <CheckCircle className="w-4 h-4 text-emerald-400" />
              ) : (
                <AlertTriangle className="w-4 h-4 text-amber-400" />
              )}
              <span className="text-sm text-slate-300">MC Verified</span>
            </div>
            <div className="flex items-center gap-2">
              {partner.compliance?.fmcsa_authorized ? (
                <CheckCircle className="w-4 h-4 text-emerald-400" />
              ) : (
                <AlertTriangle className="w-4 h-4 text-amber-400" />
              )}
              <span className="text-sm text-slate-300">FMCSA Authorized</span>
            </div>
            <div className="flex items-center gap-2">
              {partner.compliance?.insurance_valid ? (
                <CheckCircle className="w-4 h-4 text-emerald-400" />
              ) : (
                <AlertTriangle className="w-4 h-4 text-amber-400" />
              )}
              <span className="text-sm text-slate-300">Insurance Valid</span>
            </div>
          </div>
        </div>

        {/* Documents */}
        <div>
          <h5 className="font-medium text-white mb-3">Documents</h5>
          <div className="space-y-2">
            {partner.documents?.map((doc, index) => (
              <div key={index} className="flex items-center justify-between bg-white/5 rounded-lg p-3">
                <div className="flex items-center gap-3">
                  <FileText className="w-5 h-5 text-cyan-400" />
                  <span className="text-sm text-slate-300">{doc.type}</span>
                </div>
                <div className={`px-2 py-1 rounded text-xs ${
                  doc.status === 'verified' ? 'bg-emerald-500/20 text-emerald-400' : 'bg-amber-500/20 text-amber-400'
                }`}>
                  {doc.status}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </motion.div>
  );
}

function Onboarding() {
  const [partners, setPartners] = useState([]);
  const [selectedPartner, setSelectedPartner] = useState(null);
  const [showForm, setShowForm] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [result, setResult] = useState(null);

  // Mock data
  useEffect(() => {
    setPartners([
      {
        partner_id: 'PTR-001',
        company_name: 'Swift Logistics LLC',
        business_type: 'carrier',
        status: 'active',
        compliance: { dot_number: '2847591', mc_number: 'MC-847291', fmcsa_status: 'authorized', insurance_verified: true, dot_valid: true, mc_valid: true, fmcsa_authorized: true, insurance_valid: true },
        documents: [{ type: 'W9', status: 'verified' }, { type: 'Certificate of Insurance', status: 'verified' }],
        contact_email: 'ops@swiftlogistics.com',
        onboarding_progress: 100
      },
      {
        partner_id: 'PTR-002',
        company_name: 'Mountain Freight Services',
        business_type: 'carrier',
        status: 'pending_review',
        compliance: { dot_number: '3291847', mc_number: 'MC-192847', fmcsa_status: 'pending', insurance_verified: false, dot_valid: true, mc_valid: true, fmcsa_authorized: false, insurance_valid: false },
        documents: [{ type: 'W9', status: 'pending' }],
        contact_email: 'dispatch@mountainfreight.com',
        onboarding_progress: 30
      },
      {
        partner_id: 'PTR-003',
        company_name: 'Pacific Coast Trucking',
        business_type: 'carrier',
        status: 'active',
        compliance: { dot_number: '1928374', mc_number: 'MC-928374', fmcsa_status: 'authorized', insurance_verified: true, dot_valid: true, mc_valid: true, fmcsa_authorized: true, insurance_valid: true },
        documents: [{ type: 'W9', status: 'verified' }, { type: 'Certificate of Insurance', status: 'verified' }, { type: 'Operating Authority', status: 'verified' }],
        contact_email: 'info@pacificcoast.com',
        onboarding_progress: 100
      }
    ]);
  }, []);

  const handleSubmit = async (data) => {
    setIsLoading(true);
    try {
      const response = await processOnboarding(data);
      setResult(response.data);
      
      // Add new partner to the list
      const newPartner = {
        partner_id: data.partner_id,
        company_name: data.company_name,
        business_type: data.business_type,
        status: response.data.requires_review ? 'pending_review' : 'active',
        compliance: {
          ...data.compliance,
          dot_valid: response.data.validation_results?.compliance?.dot_valid || false,
          mc_valid: response.data.validation_results?.compliance?.mc_valid || false,
          fmcsa_authorized: response.data.validation_results?.compliance?.fmcsa_authorized || false,
          insurance_valid: response.data.validation_results?.compliance?.insurance_valid || false
        },
        documents: data.documents.map(doc => ({
          type: doc.type,
          status: doc.confidence > 0.8 ? 'verified' : 'pending'
        })),
        contact_email: data.contact_email,
        onboarding_progress: response.data.requires_review ? 50 : 100
      };
      
      setPartners(prev => [newPartner, ...prev]);
      setShowForm(false);
    } catch (error) {
      console.error('Onboarding failed:', error);
      setResult({
        requires_review: true,
        confidence: 0,
        result: { message: 'Onboarding request submitted. Please check connectivity.' }
      });
    } finally {
      setIsLoading(false);
    }
  };

  const filteredPartners = partners.filter(p =>
    p.company_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    p.partner_id.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      className="space-y-6"
    >
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="font-display font-bold text-2xl text-white">Partner Onboarding</h1>
          <p className="text-slate-400">AI-powered compliance verification and document classification</p>
        </div>
        <button
          onClick={() => setShowForm(!showForm)}
          className="btn btn-primary"
        >
          <Users className="w-5 h-5" />
          {showForm ? 'View Partners' : 'New Partner'}
        </button>
      </div>

      {/* Result Alert */}
      {result && (
        <motion.div
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className={`glass rounded-xl p-4 border ${
            result.requires_review ? 'border-amber-500/30 bg-amber-500/10' : 'border-emerald-500/30 bg-emerald-500/10'
          }`}
        >
          <div className="flex items-center gap-3">
            {result.requires_review ? (
              <AlertTriangle className="w-6 h-6 text-amber-400" />
            ) : (
              <CheckCircle className="w-6 h-6 text-emerald-400" />
            )}
            <div>
              <p className="font-medium text-white">{result.result?.message || 'Processing complete'}</p>
              <p className="text-sm text-slate-400">Confidence: {(result.confidence * 100).toFixed(1)}%</p>
            </div>
            <button 
              onClick={() => setResult(null)}
              className="ml-auto text-slate-400 hover:text-white"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </motion.div>
      )}

      {showForm ? (
        <div className="glass rounded-2xl p-6">
          <h2 className="font-display font-semibold text-lg text-white mb-6">Add New Partner</h2>
          <OnboardingForm onSubmit={handleSubmit} isLoading={isLoading} />
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 space-y-4">
            {/* Search */}
            <div className="relative">
              <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
              <input
                type="text"
                placeholder="Search partners..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full pl-12"
              />
            </div>

            {/* Partners Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {filteredPartners.map((partner, index) => (
                <PartnerCard
                  key={partner.partner_id}
                  partner={partner}
                  onSelect={setSelectedPartner}
                />
              ))}
            </div>
          </div>

          {/* Partner Detail */}
          <div>
            {selectedPartner ? (
              <PartnerDetail
                partner={selectedPartner}
                onClose={() => setSelectedPartner(null)}
              />
            ) : (
              <div className="glass rounded-2xl p-6 text-center">
                <Users className="w-12 h-12 text-slate-500 mx-auto mb-4" />
                <p className="text-slate-400">Select a partner to view details</p>
              </div>
            )}
          </div>
        </div>
      )}
    </motion.div>
  );
}

export default Onboarding;