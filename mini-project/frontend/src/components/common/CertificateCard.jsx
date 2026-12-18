import { useMemo, useState } from 'react';
import client from '../../api/client';
import Button from './Button';

function formatTitleCase(name) {
  if (!name) return '';
  return name
    .trim()
    .split(/\s+/)
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1).toLowerCase())
    .join(' ');
}

function CornerOrnament({ position }) {
  const rotationMap = {
    'top-left': 'rotate(0)',
    'top-right': 'scale(-1, 1)',
    'bottom-left': 'scale(1, -1)',
    'bottom-right': 'scale(-1, -1)',
  };

  const posClassMap = {
    'top-left': 'top-1.5 left-1.5',
    'top-right': 'top-1.5 right-1.5',
    'bottom-left': 'bottom-1.5 left-1.5',
    'bottom-right': 'bottom-1.5 right-1.5',
  };

  return (
    <svg
      viewBox="0 0 64 64"
      className={`pointer-events-none absolute w-11 h-11 sm:w-14 sm:h-14 z-20 ${posClassMap[position]}`}
      aria-hidden="true"
    >
      <g transform={`translate(32,32) ${rotationMap[position]} translate(-32,-32)`}>
        <path
          d="M4 4 H36 M4 4 V36"
          stroke="#0F172A"
          strokeWidth="2.5"
          fill="none"
          strokeLinecap="round"
        />
        <path
          d="M9 9 H28 C21 12 16 17 13 24 C11 18 11 13 9 9 Z"
          fill="none"
          stroke="#B48A3E"
          strokeWidth="1.6"
        />
        <path
          d="M9 9 C18 9 23 14 27 21 C20 18 15 18 12 24 C10 18 9 13 9 9 Z"
          fill="#B48A3E"
          fillOpacity="0.22"
        />
        <path
          d="M4 16 C12 16 16 12 16 4"
          stroke="#B48A3E"
          strokeWidth="1.4"
          fill="none"
        />
        <circle cx="13" cy="13" r="2.2" fill="#B48A3E" />
      </g>
    </svg>
  );
}

function GuillocheWatermark() {
  const petals = useMemo(() => Array.from({ length: 24 }, (_, i) => i * 15), []);
  return (
    <svg
      viewBox="0 0 500 500"
      className="pointer-events-none absolute inset-0 m-auto w-[340px] h-[340px] sm:w-[440px] sm:h-[440px] opacity-[0.08] select-none"
      aria-hidden="true"
    >
      <g transform="translate(250, 250)" stroke="#B48A3E" fill="none">
        {petals.map((angle) => (
          <ellipse
            key={angle}
            cx="0"
            cy="0"
            rx="195"
            ry="68"
            strokeWidth="1.1"
            transform={`rotate(${angle})`}
          />
        ))}
        <circle cx="0" cy="0" r="145" strokeWidth="1" strokeDasharray="4 4" />
        <circle cx="0" cy="0" r="105" strokeWidth="1.2" />
        <circle cx="0" cy="0" r="65" strokeWidth="1" strokeDasharray="2 3" />
      </g>
    </svg>
  );
}

function GoldSeal() {
  const points = useMemo(() => {
    const outerRadius = 46;
    const innerRadius = 40;
    const teeth = 28;
    const coords = [];
    for (let i = 0; i < teeth * 2; i += 1) {
      const r = i % 2 === 0 ? outerRadius : innerRadius;
      const angle = (Math.PI * i) / teeth;
      const x = 60 + r * Math.cos(angle);
      const y = 52 + r * Math.sin(angle);
      coords.push(`${x.toFixed(2)},${y.toFixed(2)}`);
    }
    return coords.join(' ');
  }, []);

  return (
    <svg viewBox="0 0 120 132" className="w-24 h-26 sm:w-28 sm:h-30 drop-shadow-md mx-auto" aria-label="Official LearnAI Gold Seal">
      <defs>
        <linearGradient id="sealGoldOuter" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#F5DE9E" />
          <stop offset="45%" stopColor="#D4A84F" />
          <stop offset="100%" stopColor="#8F6722" />
        </linearGradient>
        <radialGradient id="sealGoldInner" cx="38%" cy="32%" r="68%">
          <stop offset="0%" stopColor="#FBF0C9" />
          <stop offset="55%" stopColor="#CFA14A" />
          <stop offset="100%" stopColor="#9A7024" />
        </radialGradient>
        <linearGradient id="ribbonGold" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#E6C275" />
          <stop offset="50%" stopColor="#C1923B" />
          <stop offset="100%" stopColor="#8A611C" />
        </linearGradient>
      </defs>

      {/* Hanging notched ribbons */}
      <polygon points="34,78 55,78 46,126 36,116 22,123" fill="url(#ribbonGold)" stroke="#7D5817" strokeWidth="1" />
      <polygon points="65,78 86,78 98,123 84,116 74,126" fill="url(#ribbonGold)" stroke="#7D5817" strokeWidth="1" />

      {/* Scalloped medallion */}
      <polygon points={points} fill="url(#sealGoldOuter)" stroke="#8A611C" strokeWidth="1.4" />
      <circle cx="60" cy="52" r="35" fill="url(#sealGoldInner)" stroke="#F9EBC3" strokeWidth="1.2" />
      <circle cx="60" cy="52" r="30.5" fill="none" stroke="#855E19" strokeWidth="1" strokeDasharray="2.2 2" />
      <circle cx="60" cy="52" r="24" fill="none" stroke="#6E4C10" strokeWidth="0.9" />

      {/* Inner academic crest icon */}
      <path d="M60 32 L69 36 L60 40 L51 36 Z" fill="#6E4C10" />
      <path d="M54 38.5 V43 C54 44.8 66 44.8 66 43 V38.5" fill="none" stroke="#6E4C10" strokeWidth="1.3" />

      {/* Seal text */}
      <text
        x="60"
        y="56"
        textAnchor="middle"
        fill="#533807"
        fontSize="9.5"
        fontWeight="700"
        letterSpacing="1.2"
        fontFamily="Georgia, serif"
      >
        LEARNAI
      </text>
      <text
        x="60"
        y="66.5"
        textAnchor="middle"
        fill="#6B4A0E"
        fontSize="5.2"
        fontWeight="700"
        letterSpacing="1"
        fontFamily="Inter, sans-serif"
      >
        VERIFIED
      </text>
    </svg>
  );
}

export default function CertificateCard({ certificate, onError }) {
  const [downloading, setDownloading] = useState(false);

  if (!certificate) return null;

  const handleDownloadPdf = async () => {
    setDownloading(true);
    try {
      const response = await client.get(
        `/attempts/${certificate.attempt_id}/certificate/download/`,
        { responseType: 'blob' }
      );
      const blob = new Blob([response.data], { type: 'application/pdf' });
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `certificate-${certificate.certificate_code}.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch {
      if (onError) {
        onError('Failed to download PDF certificate. Please try again.');
      }
    } finally {
      setDownloading(false);
    }
  };

  const heading = certificate.grade_label?.split('(')[0]?.trim() || 'Certificate of Merit';
  const formattedName = formatTitleCase(certificate.recipient_name);
  const formattedPercentage = Number.isInteger(Number(certificate.percentage))
    ? `${Number(certificate.percentage)}%`
    : `${Number(certificate.percentage).toFixed(1)}%`;
  const issuedDate = certificate.issued_at
    ? new Date(certificate.issued_at).toLocaleDateString()
    : new Date().toLocaleDateString();

  return (
    <div className="space-y-5">
      {/* Official Certificate Container (no action buttons inside so exports stay pure) */}
      <div className="relative bg-[#FDFBF7] rounded-xl shadow-[0_20px_50px_rgba(15,23,42,0.12)] p-2.5 sm:p-3.5 border-[3px] border-[#0F172A] overflow-hidden">
        <CornerOrnament position="top-left" />
        <CornerOrnament position="top-right" />
        <CornerOrnament position="bottom-left" />
        <CornerOrnament position="bottom-right" />

        {/* Inner Double-Line Metallic Gold Frame */}
        <div className="relative border-[1.75px] border-[#B48A3E] bg-[#FDFBF7] overflow-hidden">
          <GuillocheWatermark />

          {/* Top Deep Navy Header Banner */}
          <div className="relative z-10 bg-[#0F172A] text-[#E6C57C] text-center py-3 px-6 text-[11px] sm:text-xs tracking-[0.22em] font-semibold uppercase border-b border-[#B48A3E]/60">
            LEARNAI • PERSONALIZED LEARNING &amp; ASSESSMENT PLATFORM
          </div>

          {/* Certificate Content Body */}
          <div className="relative z-10 px-6 sm:px-14 pt-8 pb-6 text-center flex flex-col items-center">
            <p className="text-[11px] sm:text-xs font-bold uppercase tracking-[0.22em] text-[#B48A3E]">
              Official Achievement Credential
            </p>

            <h2 className="font-cert-serif text-3xl sm:text-5xl font-bold text-[#0F172A] tracking-tight mt-2">
              {heading}
            </h2>

            <p className="font-cert-serif italic text-sm sm:text-base text-slate-600 mt-4">
              This certificate is proudly presented to
            </p>

            <div className="mt-2.5 px-8 sm:px-12 pb-2 border-b-[1.5px] border-[#B48A3E]">
              <p className="font-cert-serif capitalize text-3xl sm:text-4xl font-bold text-[#0F172A] tracking-wide">
                {formattedName}
              </p>
            </div>

            <p className="text-sm sm:text-[15px] text-slate-700 max-w-2xl mx-auto mt-5 leading-relaxed">
              for successfully completing{' '}
              <span className="font-semibold text-[#0F172A]">{certificate.quiz_title}</span>
              {certificate.material_title && (
                <>
                  {' '}
                  based on <span className="font-medium text-slate-800">{certificate.material_title}</span>
                </>
              )}
            </p>

            {/* Score Summary Ribbon */}
            <div className="mt-6 w-full max-w-2xl flex items-center justify-center">
              <div className="relative inline-flex flex-wrap items-center justify-center gap-x-4 gap-y-2 bg-[#F8FAFC] border-[1.5px] border-[#B48A3E] rounded-lg px-5 sm:px-8 py-3 text-xs sm:text-sm shadow-xs">
                <span className="hidden sm:inline-block w-2 h-2 rounded-full bg-[#B48A3E]/70" aria-hidden="true" />
                <div>
                  <span className="text-slate-600">Score: </span>
                  <span className="font-bold text-[#0F172A]">
                    {certificate.score} / {certificate.total_marks}
                  </span>
                </div>
                <span className="text-[#B48A3E]/60 font-light">|</span>
                <div>
                  <span className="text-slate-600">Percentage: </span>
                  <span className="font-bold text-[#0F172A]">{formattedPercentage}</span>
                </div>
                <span className="text-[#B48A3E]/60 font-light">|</span>
                <div>
                  <span className="text-slate-600">Standing: </span>
                  <span className="font-bold text-[#B48A3E]">{certificate.grade_label}</span>
                </div>
                <span className="hidden sm:inline-block w-2 h-2 rounded-full bg-[#B48A3E]/70" aria-hidden="true" />
              </div>
            </div>

            {/* Bottom Metadata & Centered Official Gold Seal */}
            <div className="w-full mt-7 pt-2 grid grid-cols-1 sm:grid-cols-3 items-end gap-4 text-xs sm:text-sm text-slate-700">
              <div className="text-center sm:text-left order-2 sm:order-1 pb-2">
                <span className="font-medium text-slate-700">Issued on {issuedDate}</span>
              </div>

              <div className="order-1 sm:order-2 flex justify-center">
                <GoldSeal />
              </div>

              <div className="text-center sm:text-right order-3 pb-2">
                <span className="font-medium text-slate-700">
                  Certificate ID:{' '}
                  <span className="font-mono text-xs sm:text-[13px] font-semibold text-[#0F172A]">
                    {certificate.certificate_code}
                  </span>
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Download Action Row Placed Outside & Below Certificate */}
      <div className="flex justify-center">
        <Button
          onClick={handleDownloadPdf}
          loading={downloading}
          className="px-6 py-2.5 rounded-xl bg-[#0F172A] hover:bg-slate-800 text-white shadow-sm font-semibold"
        >
          Download PDF Certificate
        </Button>
      </div>
    </div>
  );
}
