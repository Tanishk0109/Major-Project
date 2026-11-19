import React, { useState, useEffect } from 'react';
import { api, ApiError } from '../../services/api';
import { DropZone } from '../common/DropZone';
import { SkillAnalysisData, ExtractedSkill } from '../../types';
import { useToast } from '../../context/ToastContext';
import { useSessionActivity } from '../../context/SessionActivityContext';
import {
  Sparkles,
  Loader2,
  FileText,
  AlertTriangle,
  FolderGit2,
  Tag,
  Quote,
  Layers,
  Info,
  Filter,
} from 'lucide-react';

interface SkillAnalysisViewProps {
  initialText?: string;
  onClearInitialText?: () => void;
}

const MAX_CHARACTERS = 12000;

export const SkillAnalysisView: React.FC<SkillAnalysisViewProps> = ({
  initialText = '',
  onClearInitialText,
}) => {
  const [inputText, setInputText] = useState(initialText);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [analysisResult, setAnalysisResult] = useState<SkillAnalysisData | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [selectedCategory, setSelectedCategory] = useState<string>('All');

  // PDF upload helper within skills tab
  const [pdfFile, setPdfFile] = useState<File | null>(null);
  const [isExtractingPdf, setIsExtractingPdf] = useState(false);

  const { addToast } = useToast();
  const { addActivity } = useSessionActivity();

  useEffect(() => {
    if (initialText && initialText.trim().length > 0) {
      setInputText(initialText.slice(0, MAX_CHARACTERS));
    }
  }, [initialText]);

  const handlePdfUploadForText = async (file: File) => {
    setPdfFile(file);
    setIsExtractingPdf(true);
    setErrorMessage(null);

    try {
      const res = await api.validateCredential(file);
      const text = res.validation?.text_extraction?.extracted_text || '';
      if (!text.trim()) {
        throw new Error('No readable text was found in the uploaded PDF.');
      }
      setInputText(text.slice(0, MAX_CHARACTERS));
      addToast('success', `Extracted ${text.length} characters from ${file.name}`);
    } catch (err: any) {
      const msg = err instanceof ApiError ? err.message : 'Failed to extract text from PDF';
      setErrorMessage(msg);
      addToast('error', 'PDF Extraction Failed', msg);
    } finally {
      setIsExtractingPdf(false);
    }
  };

  const handleRunAnalysis = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    const cleanText = inputText.trim();
    if (!cleanText) {
      setErrorMessage('Please provide document text or upload a PDF before running skill analysis.');
      return;
    }

    setIsAnalyzing(true);
    setErrorMessage(null);

    try {
      const response = await api.analyzeSkills(cleanText);
      setAnalysisResult(response.analysis);
      addToast('success', 'Skills and projects analyzed successfully!');

      addActivity({
        type: 'skill_analysis',
        title: 'Skill Extraction Completed',
        filename: pdfFile ? pdfFile.name : 'Document Text Analysis',
        status: 'success',
        details: `Extracted ${response.analysis.skills.length} skills & ${response.analysis.projects.length} projects`,
      });
    } catch (err: any) {
      const msg =
        err instanceof ApiError
          ? err.message
          : 'Skill analysis failed. Check the backend configuration and try again.';
      setErrorMessage(msg);
      addToast('error', 'Skill Analysis Failed', msg);

      addActivity({
        type: 'skill_analysis',
        title: 'Skill Extraction Failed',
        filename: pdfFile ? pdfFile.name : 'Document Text Analysis',
        status: 'error',
        details: msg,
      });
    } finally {
      setIsAnalyzing(false);
    }
  };

  // Group skills by category
  const categories = ['All'];
  if (analysisResult?.skills) {
    const cats = Array.from(new Set(analysisResult.skills.map((s) => s.category || 'Other')));
    categories.push(...cats);
  }

  const filteredSkills =
    analysisResult?.skills.filter((skill) => {
      if (selectedCategory === 'All') return true;
      return (skill.category || 'Other') === selectedCategory;
    }) || [];

  return (
    <div className="space-y-6">
      {/* Local analysis information banner */}
      <div className="p-4 rounded-xl bg-purple-950/30 border border-purple-500/30 flex items-start gap-3">
        <Sparkles className="w-5 h-5 text-purple-400 flex-shrink-0 mt-0.5" />
        <div className="text-xs text-purple-200/90 leading-relaxed space-y-1">
          <p className="font-semibold text-purple-100 flex items-center gap-2">
            Skill & Experience Extraction
            <span className="text-[10px] font-mono px-1.5 py-0.2 rounded bg-purple-500/20 text-purple-300 border border-purple-500/30">
              Local NLP
            </span>
          </p>
          <p className="text-purple-300/80">
            Extracted competencies, technologies, and projects are identified from the document using
            local evidence-based rules and technology relationships. Cross-reference results with the
            verified academic credential.
          </p>
        </div>
      </div>

      {/* Input Section */}
      <div className="custom-card p-6 space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-slate-800 gap-2">
          <div>
            <h2 className="text-base font-semibold text-slate-100 flex items-center gap-2">
              <FileText className="w-5 h-5 text-purple-400" />
              Document Text Source
            </h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Paste credential / transcript text or upload a PDF to extract text automatically.
            </p>
          </div>

          <div className="text-xs font-mono text-slate-400">
            {inputText.length.toLocaleString()} / {MAX_CHARACTERS.toLocaleString()} chars
          </div>
        </div>

        {/* Optional PDF drop to populate text */}
        {!inputText && (
          <div className="p-4 rounded-xl bg-slate-950/60 border border-slate-800">
            <DropZone
              onFileSelect={handlePdfUploadForText}
              selectedFile={pdfFile}
              onClear={() => {
                setPdfFile(null);
                setInputText('');
              }}
              disabled={isExtractingPdf || isAnalyzing}
              label="Drop PDF here to automatically extract text for local analysis"
            />
            {isExtractingPdf && (
              <div className="flex items-center gap-2 text-xs text-blue-400 mt-2">
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
                <span>Extracting document text via backend...</span>
              </div>
            )}
          </div>
        )}

        {/* Text input area */}
        <div className="space-y-2">
          <textarea
            value={inputText}
            onChange={(e) => setInputText(e.target.value.slice(0, MAX_CHARACTERS))}
            rows={8}
            placeholder="Paste academic transcript text, degree contents, or syllabus coursework details here..."
            className="w-full custom-input font-mono text-xs leading-relaxed resize-y"
            disabled={isAnalyzing}
          />
        </div>

        {/* Trigger Bar */}
        <div className="flex flex-col sm:flex-row items-center justify-between gap-3 pt-1">
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <Info className="w-4 h-4 text-purple-400" />
            <span>Contact details are redacted before document analysis.</span>
          </div>

          <div className="flex items-center gap-2 w-full sm:w-auto">
            {inputText && (
              <button
                type="button"
                onClick={() => {
                  setInputText('');
                  setPdfFile(null);
                  if (onClearInitialText) onClearInitialText();
                }}
                disabled={isAnalyzing}
                className="px-4 py-2.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold transition-colors"
              >
                Clear
              </button>
            )}

            <button
              onClick={() => handleRunAnalysis()}
              disabled={!inputText.trim() || isAnalyzing}
              className="flex-1 sm:flex-initial px-6 py-2.5 rounded-lg bg-purple-600 hover:bg-purple-500 disabled:opacity-50 text-white text-xs font-semibold shadow-md shadow-purple-600/20 flex items-center justify-center gap-2 transition-colors"
            >
              {isAnalyzing ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Analyzing document...
                </>
              ) : (
                <>
                  <Sparkles className="w-4 h-4" />
                  Analyze Skills & Projects
                </>
              )}
            </button>
          </div>
        </div>

        {/* Error message */}
        {errorMessage && (
          <div className="p-4 rounded-xl bg-rose-950/40 border border-rose-800/60 text-rose-200 text-xs flex items-start gap-3">
            <AlertTriangle className="w-5 h-5 text-rose-400 flex-shrink-0 mt-0.5" />
            <div className="space-y-1">
              <p className="font-semibold text-rose-100">Skill Analysis Error</p>
              <p className="text-rose-300 leading-relaxed">{errorMessage}</p>
            </div>
          </div>
        )}
      </div>

      {/* Analysis Results Display */}
      {analysisResult && (
        <div className="space-y-6 animate-in fade-in-50 duration-300">
          {/* Executive Summary Card */}
          <div className="custom-card p-6 border-purple-500/30 space-y-3 bg-gradient-to-r from-purple-950/30 via-slate-900 to-slate-900">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-purple-200 flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-purple-400" />
                Executive Summary
              </h3>
              <span className="text-[11px] font-mono px-2 py-0.5 rounded-full bg-purple-500/10 text-purple-300 border border-purple-500/20">
                Grounded Extraction
              </span>
            </div>
            <p className="text-xs sm:text-sm text-slate-200 leading-relaxed">
              {analysisResult.summary || 'Summary not available.'}
            </p>
          </div>

          {/* Skills Breakdown Card */}
          <div className="custom-card p-6 space-y-5">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-slate-800 gap-3">
              <div>
                <h3 className="text-sm font-semibold text-slate-100 flex items-center gap-2">
                  <Layers className="w-4 h-4 text-blue-400" />
                  Extracted Skills & Competencies ({analysisResult.skills.length})
                </h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  Verified keywords with direct quotes cited from the document.
                </p>
              </div>

              {/* Category Filter Chips */}
              {categories.length > 2 && (
                <div className="flex flex-wrap items-center gap-1.5">
                  <Filter className="w-3.5 h-3.5 text-slate-500 mr-1" />
                  {categories.map((cat) => (
                    <button
                      key={cat}
                      onClick={() => setSelectedCategory(cat)}
                      className={`px-2.5 py-1 rounded-md text-xs font-medium transition-colors ${
                        selectedCategory === cat
                          ? 'bg-blue-600 text-white'
                          : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
                      }`}
                    >
                      {cat}
                    </button>
                  ))}
                </div>
              )}
            </div>

            {filteredSkills.length === 0 ? (
              <p className="text-xs text-slate-400 italic">No skills match the selected category.</p>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
                {filteredSkills.map((skill: ExtractedSkill, idx: number) => {
                  const isExplicit = skill.evidence_type === 'explicit';

                  return (
                    <div
                      key={idx}
                      className="p-4 rounded-xl bg-slate-950/70 border border-slate-800 space-y-2 hover:border-slate-700 transition-colors"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-sm font-semibold text-slate-100">{skill.name}</span>
                        <div className="flex items-center gap-1.5">
                          <span className="px-2 py-0.5 rounded text-[10px] font-medium bg-slate-800 text-slate-300 border border-slate-700">
                            {skill.category}
                          </span>
                          <span
                            className={`px-1.5 py-0.5 rounded text-[10px] font-semibold uppercase tracking-wider ${
                              isExplicit
                                ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                                : 'bg-amber-500/10 text-amber-400 border border-amber-500/20'
                            }`}
                          >
                            {skill.evidence_type}
                          </span>
                        </div>
                      </div>

                      {skill.evidence && (
                        <div className="flex items-start gap-2 pt-1 text-xs text-slate-400 bg-slate-900/60 p-2.5 rounded-lg border border-slate-800/80">
                          <Quote className="w-3.5 h-3.5 text-slate-500 flex-shrink-0 mt-0.5" />
                          <p className="italic leading-relaxed text-[11px] text-slate-300 break-words">
                            "{skill.evidence}"
                          </p>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {/* Extracted Projects Card */}
          {analysisResult.projects && analysisResult.projects.length > 0 && (
            <div className="custom-card p-6 space-y-4">
              <div className="pb-3 border-b border-slate-800">
                <h3 className="text-sm font-semibold text-slate-100 flex items-center gap-2">
                  <FolderGit2 className="w-4 h-4 text-emerald-400" />
                  Identified Academic & Capstone Projects ({analysisResult.projects.length})
                </h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  Projects mentioned or documented in the credential coursework.
                </p>
              </div>

              <div className="space-y-3">
                {analysisResult.projects.map((proj, idx) => (
                  <div
                    key={idx}
                    className="p-4 rounded-xl bg-slate-950/70 border border-slate-800 space-y-2"
                  >
                    <p className="text-sm font-bold text-slate-100">{proj.name}</p>
                    <p className="text-xs text-slate-300 leading-relaxed">{proj.description}</p>
                    {proj.technologies && proj.technologies.length > 0 && (
                      <div className="flex flex-wrap items-center gap-1.5 pt-1">
                        <Tag className="w-3 h-3 text-slate-500 mr-1" />
                        {proj.technologies.map((t, tidx) => (
                          <span
                            key={tidx}
                            className="px-2 py-0.5 rounded text-[11px] font-mono bg-blue-500/10 text-blue-300 border border-blue-500/20"
                          >
                            {t}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
