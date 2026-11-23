import React from "react";
import { Sparkles, ArrowRight, CheckCircle2, Languages, Clock } from "lucide-react";
import { motion } from "framer-motion";

interface LandingHeroProps {
  onStartClick: () => void;
}

export const LandingHero: React.FC<LandingHeroProps> = ({ onStartClick }) => {
  return (
    <section className="pt-10 pb-16 sm:pt-14 sm:pb-20">
      <div className="max-w-5xl mx-auto px-4 sm:px-6 text-center">
        {/* Subtle pill */}
        <motion.div 
          initial={{ opacity: 0, y: -8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
          className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-medium border mb-6"
          style={{
            backgroundColor: "var(--accent-subtle)",
            color: "var(--accent)",
            borderColor: "var(--accent-border)",
          }}
        >
          <Sparkles className="w-3.5 h-3.5" />
          <span>AI-Powered Video & Audio-to-Knowledge Platform</span>
        </motion.div>

        {/* Editorial Headline */}
        <motion.h1 
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.1 }}
          className="font-editorial text-4xl sm:text-6xl md:text-7xl font-normal tracking-tight max-w-4xl mx-auto leading-[1.08] mb-6"
          style={{ color: "var(--text-primary)" }}
        >
          Hours of content. <br className="hidden sm:inline" />
          <span className="italic" style={{ color: "var(--accent)" }}>Minutes of understanding.</span>
        </motion.h1>

        {/* Subtitle */}
        <motion.p 
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.2 }}
          className="text-base sm:text-lg max-w-2xl mx-auto mb-8 font-normal leading-relaxed"
          style={{ color: "var(--text-secondary)" }}
        >
          Turn 2-hour lectures, technical tutorials, podcasts, seminars, and meeting recordings into clean, structured notes you can actually read.
        </motion.p>

        {/* Primary CTA */}
        <motion.div 
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, delay: 0.3 }}
          className="flex flex-col sm:flex-row items-center justify-center gap-3 sm:gap-4 mb-14"
        >
          <button
            onClick={onStartClick}
            className="w-full sm:w-auto px-6 py-3 rounded-lg font-medium text-sm sm:text-base flex items-center justify-center gap-2 shadow-md transition-all duration-200 hover:opacity-95 hover:shadow-lg active:scale-[0.98]"
            style={{
              backgroundColor: "var(--accent)",
              color: "var(--accent-fg)",
            }}
          >
            <span>Start creating notes</span>
            <ArrowRight className="w-4 h-4" />
          </button>
          
          <div className="flex items-center gap-2 text-xs font-medium px-4 py-2 rounded-lg border"
            style={{
              backgroundColor: "var(--bg-surface)",
              borderColor: "var(--border-subtle)",
              color: "var(--text-muted)",
            }}
          >
            <Languages className="w-3.5 h-3.5" />
            <span>English & বাংলা Unicode Supported</span>
          </div>
        </motion.div>

        {/* Visual Transformation Showcase (Raw input -> Structured Document) */}
        <motion.div 
          initial={{ opacity: 0, scale: 0.98 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.6, delay: 0.4 }}
          className="p-4 sm:p-6 rounded-2xl border text-left shadow-card relative overflow-hidden"
          style={{
            backgroundColor: "var(--bg-surface)",
            borderColor: "var(--border-subtle)",
          }}
        >
          <div className="flex items-center justify-between border-b pb-4 mb-5"
            style={{ borderColor: "var(--border-subtle)" }}
          >
            <div className="flex items-center gap-2">
              <span className="w-2.5 h-2.5 rounded-full bg-red-400"></span>
              <span className="w-2.5 h-2.5 rounded-full bg-amber-400"></span>
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-400"></span>
              <span className="text-xs font-mono font-medium ml-2" style={{ color: "var(--text-muted)" }}>
                Transformation Preview: 1h 48m Lecture → 4-Page Executive Knowledge Brief
              </span>
            </div>
            <div className="hidden sm:flex items-center gap-2 text-xs font-mono" style={{ color: "var(--accent)" }}>
              <Clock className="w-3.5 h-3.5" />
              <span>Saves ~1h 35m reading time</span>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-12 gap-6 items-center">
            {/* Input Representation */}
            <div className="md:col-span-5 p-4 rounded-xl border flex flex-col justify-between"
              style={{
                backgroundColor: "var(--bg-subtle)",
                borderColor: "var(--border-subtle)",
              }}
            >
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-[11px] font-mono uppercase tracking-wider font-semibold" style={{ color: "var(--text-muted)" }}>
                    Source Content
                  </span>
                  <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-red-500/10 text-red-600 font-medium">
                    108 Minutes
                  </span>
                </div>
                <h4 className="font-medium text-sm mb-1" style={{ color: "var(--text-primary)" }}>
                  Distributed Systems & Consensus Algorithms in Practice
                </h4>
                <p className="text-xs line-clamp-2" style={{ color: "var(--text-secondary)" }}>
                  Deep dive lecture covering Raft, Paxos, network partitions, and quorum reads with conversational interruptions and Q&A.
                </p>
              </div>

              <div className="mt-4 pt-3 border-t text-[11px] flex items-center justify-between"
                style={{ borderColor: "var(--border-subtle)", color: "var(--text-muted)" }}
              >
                <span>Raw Transcript: 18,420 words</span>
                <span className="text-amber-600 font-medium">Conversational noise: ~65%</span>
              </div>
            </div>

            {/* Transform Arrow */}
            <div className="md:col-span-2 flex flex-col items-center justify-center py-2">
              <div className="w-9 h-9 rounded-full flex items-center justify-center shadow-sm"
                style={{
                  backgroundColor: "var(--accent)",
                  color: "var(--accent-fg)",
                }}
              >
                <Sparkles className="w-4 h-4" />
              </div>
              <span className="text-[11px] font-mono mt-1 font-medium" style={{ color: "var(--text-muted)" }}>
                AI Synthesizer
              </span>
            </div>

            {/* Output Representation */}
            <div className="md:col-span-5 p-4 rounded-xl border flex flex-col justify-between"
              style={{
                backgroundColor: "var(--bg-canvas)",
                borderColor: "var(--accent-border)",
              }}
            >
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-[11px] font-mono uppercase tracking-wider font-semibold" style={{ color: "var(--accent)" }}>
                    Structured Document
                  </span>
                  <span className="text-[11px] font-mono px-2 py-0.5 rounded font-medium"
                    style={{
                      backgroundColor: "var(--accent-subtle)",
                      color: "var(--accent)",
                    }}
                  >
                    Smart Notes (4 Pages)
                  </span>
                </div>
                <h4 className="font-editorial text-lg font-medium mb-1 leading-snug" style={{ color: "var(--text-primary)" }}>
                  Consensus in Distributed Systems: The Complete Field Guide
                </h4>
                <div className="space-y-1.5 mt-2">
                  <div className="flex items-start gap-1.5 text-xs" style={{ color: "var(--text-secondary)" }}>
                    <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0 mt-0.5" />
                    <span>Key arguments, state-machine replication, and quorum proofs</span>
                  </div>
                  <div className="flex items-start gap-1.5 text-xs" style={{ color: "var(--text-secondary)" }}>
                    <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 shrink-0 mt-0.5" />
                    <span>Exact timestamps associated with partition failure scenarios</span>
                  </div>
                </div>
              </div>

              <div className="mt-4 pt-3 border-t text-[11px] flex items-center justify-between"
                style={{ borderColor: "var(--border-subtle)", color: "var(--text-muted)" }}
              >
                <span>Format: PDF / TXT / SRT</span>
                <span className="text-emerald-700 font-medium">Ready to read</span>
              </div>
            </div>
          </div>
        </motion.div>
      </div>
    </section>
  );
};
