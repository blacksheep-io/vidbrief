import React from "react";
import { Moon, Sun, Sparkles, FolderArchive } from "lucide-react";
import { APP_NAME } from "@/lib/constants";

interface NavbarProps {
  darkMode: boolean;
  onToggleDarkMode: () => void;
  onOpenLibrary: () => void;
  onNewBrief: () => void;
  activeView: "workspace" | "processing" | "results" | "library";
}

export const Navbar: React.FC<NavbarProps> = ({
  darkMode,
  onToggleDarkMode,
  onOpenLibrary,
  onNewBrief,
  activeView,
}) => {
  return (
    <header className="sticky top-0 z-40 backdrop-blur-md border-b transition-colors duration-200"
      style={{
        backgroundColor: darkMode ? "rgba(13, 14, 18, 0.85)" : "rgba(250, 249, 246, 0.85)",
        borderColor: "var(--border-subtle)",
      }}
    >
      <div className="max-w-6xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
        {/* Brand */}
        <div 
          onClick={onNewBrief}
          className="flex items-center gap-3 cursor-pointer group select-none"
        >
          <div 
            className="w-9 h-9 rounded-lg flex items-center justify-center font-bold text-lg shadow-sm transition-transform duration-200 group-hover:scale-105"
            style={{
              backgroundColor: "var(--accent)",
              color: "var(--accent-fg)",
            }}
          >
            VB
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-editorial text-2xl tracking-tight font-medium" style={{ color: "var(--text-primary)" }}>
                {APP_NAME}
              </span>
              <span 
                className="text-[10px] font-mono uppercase tracking-wider px-1.5 py-0.5 rounded border font-semibold"
                style={{
                  backgroundColor: "var(--bg-subtle)",
                  color: "var(--text-muted)",
                  borderColor: "var(--border-subtle)",
                }}
              >
                v1.0
              </span>
            </div>
            <p className="text-[11px] hidden sm:block tracking-wide" style={{ color: "var(--text-muted)" }}>
              Hours of content. Minutes of understanding.
            </p>
          </div>
        </div>

        {/* Center / Actions */}
        <div className="flex items-center gap-2 sm:gap-3">
          <button
            onClick={onNewBrief}
            className={`px-3 py-1.5 text-xs sm:text-sm font-medium rounded-md transition-all flex items-center gap-1.5 ${
              activeView === "workspace" ? "shadow-sm" : ""
            }`}
            style={{
              backgroundColor: activeView === "workspace" ? "var(--accent)" : "transparent",
              color: activeView === "workspace" ? "var(--accent-fg)" : "var(--text-secondary)",
            }}
          >
            <Sparkles className="w-3.5 h-3.5" />
            <span>New Brief</span>
          </button>

          <button
            onClick={onOpenLibrary}
            className="px-3 py-1.5 text-xs sm:text-sm font-medium rounded-md transition-all flex items-center gap-1.5 hover:opacity-80"
            style={{
              backgroundColor: "var(--bg-subtle)",
              color: "var(--text-secondary)",
              borderColor: "var(--border-subtle)",
            }}
          >
            <FolderArchive className="w-3.5 h-3.5" />
            <span>Library</span>
          </button>

          {/* Theme toggle */}
          <button
            onClick={onToggleDarkMode}
            aria-label="Toggle Dark Mode"
            className="w-9 h-9 rounded-md border flex items-center justify-center transition-colors hover:opacity-80"
            style={{
              backgroundColor: "var(--bg-subtle)",
              borderColor: "var(--border-subtle)",
              color: "var(--text-secondary)",
            }}
          >
            {darkMode ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          </button>
        </div>
      </div>
    </header>
  );
};
