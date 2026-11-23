import React from "react";
import { APP_NAME, APP_TAGLINE } from "@/lib/constants";
import { FileText, Sparkles, Shield, Cpu } from "lucide-react";

export const Footer: React.FC = () => {
  return (
    <footer 
      className="border-t mt-20 transition-colors duration-200"
      style={{
        backgroundColor: "var(--bg-surface)",
        borderColor: "var(--border-subtle)",
      }}
    >
      <div className="max-w-6xl mx-auto px-4 sm:px-6 py-12">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
          {/* Brand Col */}
          <div className="md:col-span-2">
            <div className="flex items-center gap-2 mb-3">
              <div 
                className="w-7 h-7 rounded-md flex items-center justify-center font-bold text-sm"
                style={{
                  backgroundColor: "var(--accent)",
                  color: "var(--accent-fg)",
                }}
              >
                VB
              </div>
              <span className="font-editorial text-2xl font-medium tracking-tight" style={{ color: "var(--text-primary)" }}>
                {APP_NAME}
              </span>
            </div>
            <p className="text-sm max-w-sm mb-4 leading-relaxed" style={{ color: "var(--text-secondary)" }}>
              {APP_TAGLINE} An intelligent knowledge extraction platform that turns long-form video, podcasts, and recordings into structured, publication-grade reading documents.
            </p>
            <div className="flex items-center gap-3 text-xs" style={{ color: "var(--text-muted)" }}>
              <span className="flex items-center gap-1">
                <Cpu className="w-3.5 h-3.5" /> Faster-Whisper
              </span>
              <span>•</span>
              <span className="flex items-center gap-1">
                <Sparkles className="w-3.5 h-3.5" /> Hierarchical AI
              </span>
              <span>•</span>
              <span className="flex items-center gap-1">
                <FileText className="w-3.5 h-3.5" /> ReportLab PDF
              </span>
            </div>
          </div>

          {/* Features Col */}
          <div>
            <h4 className="text-xs uppercase font-mono tracking-wider font-semibold mb-3" style={{ color: "var(--text-primary)" }}>
              Capabilities
            </h4>
            <ul className="space-y-2 text-sm" style={{ color: "var(--text-secondary)" }}>
              <li className="flex items-center gap-2">
                <svg className="w-3.5 h-3.5 text-red-500 fill-current" viewBox="0 0 24 24">
                  <path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"/>
                </svg>
                <span>YouTube Lecture Transcripts</span>
              </li>
              <li>Podcasts & Meeting Recordings</li>
              <li>English & বাংলা Unicode Support</li>
              <li>3 Configurable Reading Depths</li>
              <li>Structured PDF, TXT & SRT Export</li>
            </ul>
          </div>

          {/* Privacy & Principles */}
          <div>
            <h4 className="text-xs uppercase font-mono tracking-wider font-semibold mb-3" style={{ color: "var(--text-primary)" }}>
              Core Philosophy
            </h4>
            <p className="text-xs leading-relaxed mb-3" style={{ color: "var(--text-secondary)" }}>
              "Preserve the knowledge. Eliminate the noise. Improve the reading experience."
            </p>
            <div className="p-3 rounded-lg border text-xs leading-relaxed"
              style={{
                backgroundColor: "var(--bg-subtle)",
                borderColor: "var(--border-subtle)",
                color: "var(--text-muted)",
              }}
            >
              <div className="flex items-center gap-1 font-medium mb-1" style={{ color: "var(--text-primary)" }}>
                <Shield className="w-3 h-3 text-emerald-600" /> Private & Portable
              </div>
              Runs in Docker or locally with complete data isolation.
            </div>
          </div>
        </div>

        <div className="border-t mt-8 pt-6 flex flex-col sm:flex-row items-center justify-between text-xs gap-3"
          style={{ borderColor: "var(--border-subtle)", color: "var(--text-muted)" }}
        >
          <div>
            © {new Date().getFullYear()} {APP_NAME}. All rights reserved.
          </div>
          <div className="flex items-center gap-4">
            <span>English / বাংলা</span>
            <span>•</span>
            <span>Desktop & Mobile Optimized</span>
          </div>
        </div>
      </div>
    </footer>
  );
};
