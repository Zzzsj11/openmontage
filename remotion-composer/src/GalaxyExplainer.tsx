import React, { useMemo } from "react";
import {
  AbsoluteFill,
  Sequence,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
  Easing,
} from "remotion";
import { loadFont } from "@remotion/google-fonts/SpaceGrotesk";
import { z } from "zod";

const { fontFamily } = loadFont("normal", {
  weights: ["400", "700"],
  subsets: ["latin"],
});

// ---------------------------------------------------------------------------
// Types & Zod Schema
// ---------------------------------------------------------------------------
export type GalaxyExplainerProps = z.infer<typeof galaxyExplainerPropsSchema>;

export const galaxyExplainerPropsSchema = z.object({
  // No external assets needed — everything is programmatic
});

// ---------------------------------------------------------------------------
// Constants
// ---------------------------------------------------------------------------
const FPS = 30;
const TOTAL_SECONDS = 30;
const TOTAL_FRAMES = TOTAL_SECONDS * FPS; // 900

// Scene timing (in frames)
const SCENES = [
  { start: 0, end: 150, text: "这是我们的家园——\n银河系。" },
  { start: 150, end: 360, text: "直径十万光年，\n千亿颗恒星在此旋转。" },
  { start: 360, end: 600, text: "太阳系，只是猎户臂上\n一个微小的光点。" },
  { start: 600, end: 840, text: "但正是这个光点，\n孕育了独一无二的生命。" },
  { start: 840, end: 900, text: "仰望星空，即是回家。" },
];

// Colors: deep cosmos palette
const COLORS = {
  bg: "#050510",
  starWhite: "#FFFFFF",
  starDim: "#8899BB",
  nebulaPurple: "#6B21A8",
  nebulaBlue: "#1D4ED8",
  nebulaTeal: "#0D9488",
  gold: "#F5C470",
  earthBlue: "#3B82F6",
  earthGlow: "#60A5FA",
  accentCyan: "#22D3EE",
  textWhite: "#F8FAFC",
  textDim: "#94A3B8",
};

// ---------------------------------------------------------------------------
// Utility: deterministic random (seeded)
// ---------------------------------------------------------------------------
function mulberry32(seed: number) {
  return () => {
    seed |= 0;
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// ---------------------------------------------------------------------------
// Star Field Component
// ---------------------------------------------------------------------------
const StarField: React.FC<{ frame: number; count?: number; twinkleSpeed?: number }> = ({
  frame,
  count = 200,
  twinkleSpeed = 0.03,
}) => {
  const stars = useMemo(() => {
    const rng = mulberry32(42);
    return Array.from({ length: count }, (_, i) => ({
      cx: rng() * 1920,
      cy: rng() * 1080,
      r: 0.3 + rng() * 1.7,
      phase: rng() * Math.PI * 2,
      speed: 0.3 + rng() * 1.0,
      baseOpacity: 0.3 + rng() * 0.7,
    }));
  }, [count]);

  return (
    <svg width={1920} height={1080} style={{ position: "absolute", top: 0, left: 0 }}>
      {stars.map((star, i) => {
        const twinkle = Math.sin(frame * twinkleSpeed * star.speed + star.phase);
        const opacity = star.baseOpacity * (0.5 + 0.5 * twinkle);
        return (
          <circle
            key={i}
            cx={star.cx}
            cy={star.cy}
            r={star.r}
            fill="white"
            opacity={Math.max(0.05, opacity)}
          />
        );
      })}
    </svg>
  );
};

// ---------------------------------------------------------------------------
// Galaxy Spiral Component — logarithmic spiral with particle dots
// ---------------------------------------------------------------------------
const GalaxySpiral: React.FC<{
  frame: number;
  opacity?: number;
  rotation?: number;
  scale?: number;
}> = ({ frame, opacity = 1, rotation = 0, scale = 1 }) => {
  const particles = useMemo(() => {
    const rng = mulberry32(99);
    const pts: { x: number; y: number; r: number; color: string; phase: number }[] = [];
    const arms = 2;
    const particlesPerArm = 120;
    const centerX = 960;
    const centerY = 540;

    const armColors = [
      ["#6B21A8", "#1D4ED8", "#0D9488"],
      ["#0D9488", "#1D4ED8", "#6B21A8"],
    ];

    for (let arm = 0; arm < arms; arm++) {
      for (let i = 0; i < particlesPerArm; i++) {
        const t = (i / particlesPerArm) * 5;
        const angle = t * 1.5 + (arm * Math.PI) / arms;
        const radius = t * 60;
        const spread = 5 + t * 8;

        const dx = (rng() - 0.5) * spread;
        const dy = (rng() - 0.5) * spread;

        const colorIdx = Math.floor((i / particlesPerArm) * armColors[arm].length);
        const color = armColors[arm][Math.min(colorIdx, armColors[arm].length - 1)];

        pts.push({
          x: centerX + Math.cos(angle) * radius + dx,
          y: centerY + Math.sin(angle) * radius + dy,
          r: 1 + rng() * 3,
          color,
          phase: rng() * Math.PI * 2,
        });
      }
    }
    return pts;
  }, []);

  const rot = rotation + frame * 0.002;
  const sc = scale;

  return (
    <svg width={1920} height={1080} style={{ position: "absolute", top: 0, left: 0, opacity }}>
      <g
        transform={`translate(960, 540) rotate(${(rot * 180) / Math.PI}) scale(${sc}) translate(-960, -540)`}
      >
        {particles.map((p, i) => {
          const twinkle = Math.sin(frame * 0.02 + p.phase);
          const opacity = 0.3 + 0.7 * (0.5 + 0.5 * twinkle);
          // Move from center outward
          const dx = p.x - 960;
          const dy = p.y - 540;
          const dist = Math.sqrt(dx * dx + dy * dy);
          const glow = Math.max(0, Math.min(1, dist / 500));
          return (
            <circle
              key={i}
              cx={p.x}
              cy={p.y}
              r={p.r * (0.8 + 0.4 * twinkle)}
              fill={p.color}
              opacity={opacity * (0.6 + 0.4 * (1 - glow * 0.5))}
            />
          );
        })}
        {/* Core glow */}
        <radialGradient id="coreGlow">
          <stop offset="0%" stopColor={COLORS.gold} stopOpacity={0.6} />
          <stop offset="30%" stopColor={COLORS.nebulaPurple} stopOpacity={0.3} />
          <stop offset="100%" stopColor={COLORS.bg} stopOpacity={0} />
        </radialGradient>
        <circle cx={960} cy={540} r={120} fill="url(#coreGlow)" opacity={0.5 + 0.3 * Math.sin(frame * 0.01)} />
      </g>
    </svg>
  );
};

// ---------------------------------------------------------------------------
// Nebula Overlay — floating colored blobs
// ---------------------------------------------------------------------------
const NebulaOverlay: React.FC<{ frame: number; opacity?: number }> = ({ frame, opacity = 1 }) => {
  const blobs = useMemo(() => {
    const rng = mulberry32(77);
    return Array.from({ length: 6 }, () => ({
      cx: rng() * 1920,
      cy: rng() * 1080,
      r: 100 + rng() * 250,
      color: [COLORS.nebulaPurple, COLORS.nebulaBlue, COLORS.nebulaTeal, COLORS.nebulaPurple][
        Math.floor(rng() * 4)
      ],
      dx: (rng() - 0.5) * 0.3,
      dy: (rng() - 0.5) * 0.3,
      phase: rng() * Math.PI * 2,
    }));
  }, []);

  return (
    <svg width={1920} height={1080} style={{ position: "absolute", top: 0, left: 0, opacity }}>
      <defs>
        {blobs.map((blob, i) => (
          <radialGradient key={i} id={`blob-${i}`}>
            <stop offset="0%" stopColor={blob.color} stopOpacity={0.15} />
            <stop offset="50%" stopColor={blob.color} stopOpacity={0.05} />
            <stop offset="100%" stopColor={blob.color} stopOpacity={0} />
          </radialGradient>
        ))}
      </defs>
      {blobs.map((blob, i) => {
        const driftX = Math.sin(frame * 0.005 + blob.phase) * 30;
        const driftY = Math.cos(frame * 0.007 + blob.phase) * 20;
        const pulse = 1 + 0.1 * Math.sin(frame * 0.01 + blob.phase);
        return (
          <circle
            key={i}
            cx={blob.cx + driftX}
            cy={blob.cy + driftY}
            r={blob.r * pulse}
            fill={`url(#blob-${i})`}
          />
        );
      })}
    </svg>
  );
};

// ---------------------------------------------------------------------------
// Earth Component — glowing blue circle
// ---------------------------------------------------------------------------
const Earth: React.FC<{ frame: number; x?: number; y?: number; scale?: number; opacity?: number }> = ({
  frame,
  x = 960,
  y = 540,
  scale = 1,
  opacity = 1,
}) => {
  const rotation = frame * 0.5;
  return (
    <svg width={1920} height={1080} style={{ position: "absolute", top: 0, left: 0, opacity }}>
      <g transform={`translate(${x}, ${y}) scale(${scale})`}>
        {/* Outer glow */}
        <circle r={130} fill="none" stroke={COLORS.earthGlow} strokeWidth={2} opacity={0.3} />
        <circle
          r={120}
          fill={COLORS.earthBlue}
          opacity={0.15}
          style={{ filter: "blur(20px)" }}
        />

        {/* Earth body */}
        <circle r={70} fill={COLORS.earthBlue} opacity={0.6} />
        <circle r={70} fill="#1A5276" opacity={0.4} />

        {/* Simplified continents */}
        <g transform={`rotate(${rotation})`} opacity={0.7}>
          {/* Continent shapes as simplified paths */}
          <ellipse cx={-15} cy={-30} rx={20} ry={12} fill="#2ECC71" opacity={0.5} />
          <ellipse cx={20} cy={-10} rx={15} ry={10} fill="#27AE60" opacity={0.4} />
          <ellipse cx={-5} cy={10} rx={18} ry={8} fill="#27AE60" opacity={0.35} />
          <ellipse cx={-30} cy={-5} rx={10} ry={15} fill="#2ECC71" opacity={0.4} />
          <ellipse cx={25} cy={15} rx={12} ry={8} fill="#27AE60" opacity={0.3} />

          {/* Clouds */}
          <ellipse cx={-20} cy={-20} rx={18} ry={4} fill="white" opacity={0.08} />
          <ellipse cx={10} cy={25} rx={14} ry={3} fill="white" opacity={0.06} />
        </g>

        {/* Atmosphere glow */}
        <circle r={72} fill="none" stroke={COLORS.earthGlow} strokeWidth={4} opacity={0.2 + 0.1 * Math.sin(frame * 0.03)} />

        {/* Highlight */}
        <ellipse cx={-20} cy={-25} rx={30} ry={20} fill="white" opacity={0.08} />
      </g>
    </svg>
  );
};

// ---------------------------------------------------------------------------
// Highlight Ring — pulsating circle marker for solar system
// ---------------------------------------------------------------------------
const HighlightRing: React.FC<{
  frame: number;
  x?: number;
  y?: number;
  opacity?: number;
}> = ({ frame, x = 1100, y = 400, opacity = 1 }) => {
  const pulse = 1 + 0.15 * Math.sin(frame * 0.04);
  const orbitAngle = frame * 0.005;
  const orbitR = 180;

  return (
    <svg width={1920} height={1080} style={{ position: "absolute", top: 0, left: 0, opacity }}>
      {/* Pulsing ring */}
      <circle
        cx={x}
        cy={y}
        r={20 * pulse}
        fill="none"
        stroke={COLORS.gold}
        strokeWidth={2}
        opacity={0.8 - 0.3 * Math.sin(frame * 0.04)}
      />
      {/* Crosshairs */}
      <line x1={x - 30} y1={y} x2={x + 30} y2={y} stroke={COLORS.gold} strokeWidth={1} opacity={0.4} />
      <line x1={x} y1={y - 30} x2={x} y2={y + 30} stroke={COLORS.gold} strokeWidth={1} opacity={0.4} />

      {/* Orbiting dot */}
      <circle
        cx={x + Math.cos(orbitAngle) * orbitR}
        cy={y + Math.sin(orbitAngle) * orbitR}
        r={3}
        fill={COLORS.accentCyan}
        opacity={0.6}
      />

      {/* Connecting dashed line */}
      <circle
        cx={x}
        cy={y}
        r={orbitR}
        fill="none"
        stroke={COLORS.accentCyan}
        strokeWidth={0.5}
        strokeDasharray="4 6"
        opacity={0.2}
      />
    </svg>
  );
};

// ---------------------------------------------------------------------------
// Caption Text — scene-specific text with fade-in per character
// ---------------------------------------------------------------------------
const SceneText: React.FC<{ frame: number; text: string; startFrame: number; endFrame: number }> = ({
  frame,
  text,
  startFrame,
  endFrame,
}) => {
  const localFrame = frame - startFrame;
  const duration = endFrame - startFrame;
  const progress = Math.min(localFrame / duration, 1);

  // Fade in over 0.5s
  const fadeIn = Math.min(localFrame / 15, 1);

  // Slide up
  const slideY = interpolate(fadeIn, [0, 1], [40, 0], { extrapolateRight: "clamp" });

  const lines = text.split("\n");
  const lineHeight = 64;

  return (
    <div
      style={{
        position: "absolute",
        bottom: 120,
        left: 0,
        width: "100%",
        textAlign: "center",
        fontFamily,
        fontWeight: 400,
        fontSize: 44,
        color: COLORS.textWhite,
        opacity: fadeIn,
        transform: `translateY(${slideY}px)`,
        textShadow: "0 2px 20px rgba(0,0,0,0.8), 0 0 40px rgba(0,0,0,0.5)",
        letterSpacing: "0.05em",
        lineHeight: 1.5,
      }}
    >
      {lines.map((line, i) => (
        <div key={i} style={{ marginBottom: i < lines.length - 1 ? 8 : 0 }}>
          {line.split("").map((char, j) => {
            const charDelay = j * 2;
            const charFade = Math.max(
              0,
              Math.min(1, (localFrame - charDelay) / 8)
            );
            return (
              <span
                key={j}
                style={{
                  opacity: charFade,
                  display: "inline",
                  transition: "opacity 0.1s",
                }}
              >
                {char === " " ? "\u00A0" : char}
              </span>
            );
          })}
        </div>
      ))}
    </div>
  );
};

// ---------------------------------------------------------------------------
// Scene Title — large title at the beginning
// ---------------------------------------------------------------------------
const SceneTitle: React.FC<{
  frame: number;
  title: string;
  subtitle?: string;
  startFrame: number;
  endFrame: number;
}> = ({ frame, title, subtitle, startFrame, endFrame }) => {
  const localFrame = frame - startFrame;
  const duration = endFrame - startFrame;

  // Fade in over 1s
  const fadeIn = spring({ frame: localFrame, fps: FPS, config: { damping: 15, stiffness: 60, mass: 1 } });
  const fadeOut = Math.max(0, 1 - (localFrame - duration + 30) / 30);

  const y = interpolate(fadeIn, [0, 1], [30, 0]);
  const opacity = fadeIn * fadeOut;

  return (
    <div
      style={{
        position: "absolute",
        top: "35%",
        left: 0,
        width: "100%",
        textAlign: "center",
        fontFamily,
        transform: `translateY(${y}px)`,
        opacity,
      }}
    >
      <div
        style={{
          fontSize: 72,
          fontWeight: 700,
          color: COLORS.textWhite,
          textShadow: "0 0 60px rgba(34, 211, 238, 0.3)",
          letterSpacing: "0.08em",
          marginBottom: 16,
        }}
      >
        {title}
      </div>
      {subtitle && (
        <div
          style={{
            fontSize: 28,
            fontWeight: 400,
            color: COLORS.textDim,
            letterSpacing: "0.15em",
          }}
        >
          {subtitle}
        </div>
      )}
    </div>
  );
};

// ---------------------------------------------------------------------------
// GalaxyExplainer Main Composition
// ---------------------------------------------------------------------------
export const GalaxyExplainer: React.FC<GalaxyExplainerProps> = (props) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  return (
    <AbsoluteFill style={{ backgroundColor: COLORS.bg }}>
      {/* Base star field — always present */}
      <StarField frame={frame} count={250} twinkleSpeed={0.025} />

      {/* Nebula — always present but opacity varies */}
      <NebulaOverlay frame={frame} opacity={0.7} />

      {/* ========== Scene 1: Galaxy Overview (0-5s) ========== */}
      <Sequence from={SCENES[0].start} durationInFrames={SCENES[0].end - SCENES[0].start}>
        <GalaxySpiral
          frame={frame - SCENES[0].start}
          opacity={1}
          scale={0.7}
          rotation={-0.3}
        />
        <SceneTitle
          frame={frame}
          title="欢迎来到银河系"
          subtitle="MILKY WAY"
          startFrame={SCENES[0].start}
          endFrame={SCENES[0].end}
        />
        <SceneText
          frame={frame}
          text={SCENES[0].text}
          startFrame={SCENES[0].start + 45}
          endFrame={SCENES[0].end}
        />
      </Sequence>

      {/* ========== Scene 2: Spiral Arms (5-12s) ========== */}
      <Sequence from={SCENES[1].start} durationInFrames={SCENES[1].end - SCENES[1].start}>
        <GalaxySpiral
          frame={frame - SCENES[1].start}
          opacity={1}
          scale={1.2 + 0.3 * Math.sin((frame - SCENES[1].start) * 0.005)}
          rotation={-0.1}
        />
        <SceneText
          frame={frame}
          text={SCENES[1].text}
          startFrame={SCENES[1].start + 30}
          endFrame={SCENES[1].end}
        />
      </Sequence>

      {/* ========== Scene 3: Solar System Highlight (12-20s) ========== */}
      <Sequence from={SCENES[2].start} durationInFrames={SCENES[2].end - SCENES[2].start}>
        <GalaxySpiral
          frame={frame - SCENES[2].start}
          opacity={0.6}
          scale={0.8}
          rotation={0}
        />
        <HighlightRing
          frame={frame - SCENES[2].start}
          x={1100}
          y={400}
          opacity={0.9}
        />
        <SceneText
          frame={frame}
          text={SCENES[2].text}
          startFrame={SCENES[2].start + 30}
          endFrame={SCENES[2].end}
        />
      </Sequence>

      {/* ========== Scene 4: Earth Emerges (20-28s) ========== */}
      <Sequence from={SCENES[3].start} durationInFrames={SCENES[3].end - SCENES[3].start}>
        <GalaxySpiral
          frame={frame - SCENES[3].start}
          opacity={0.3}
          scale={0.5}
          rotation={0.2}
        />
        <Earth
          frame={frame - SCENES[3].start}
          x={960}
          y={480}
          scale={1.5}
          opacity={1}
        />
        <SceneText
          frame={frame}
          text={SCENES[3].text}
          startFrame={SCENES[3].start + 30}
          endFrame={SCENES[3].end}
        />
      </Sequence>

      {/* ========== Scene 5: Finale (28-30s) ========== */}
      <Sequence from={SCENES[4].start} durationInFrames={SCENES[4].end - SCENES[4].start}>
        <StarField frame={frame} count={300} twinkleSpeed={0.03} />
        <SceneText
          frame={frame}
          text={SCENES[4].text}
          startFrame={SCENES[4].start}
          endFrame={SCENES[4].end}
        />
      </Sequence>

      {/* Global overlay: subtle scanline for cinematic feel */}
      <svg width={1920} height={1080} style={{ position: "absolute", top: 0, left: 0, opacity: 0.03, pointerEvents: "none" }}>
        <defs>
          <pattern id="scanlines" width={4} height={4} patternUnits="userSpaceOnUse">
            <line x1={0} y1={0} x2={4} y2={0} stroke="white" strokeWidth={1} opacity={0.5} />
          </pattern>
        </defs>
        <rect width={1920} height={1080} fill="url(#scanlines)" />
      </svg>
    </AbsoluteFill>
  );
};
