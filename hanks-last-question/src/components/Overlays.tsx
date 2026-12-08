// 2D layer drawn over the 3D render: subtitles, big pop-up texts, split-screen frame,
// transitions (dip to black, flashes) and the final THE END card.
import React from 'react';
import {AbsoluteFill} from 'remotion';
import {CUES, Cue, backOut, clamp, springy} from '../timeline';

export const FONT_STACK = "Inter, 'Helvetica Neue', Arial, sans-serif";

// Words drawn in yellow in the subtitles.
const KEYWORDS = new Set([
  'ai', 'hank', 'loser', 'fired', 'human', 'intelligent', '100-page', '10', 'seconds', 'completed', 'two', 'wins',
  '500', '4.8', 'million', 'calculator', 'wait', 'hospital', 'critical', 'alerts', 'failure', 'corrective', 'processing',
  'insufficient', 'information', 'exactly', 'investigated', 'alert-routing', 'rollback', 'restored', 'incident',
  'protecting', 'client', 'promoted', 'assistant', 'boss', 'coffee', 'machine', 'salary', 'double', 'unjustified', 'firing',
]);
const norm = (w: string) => w.toLowerCase().replace(/[^a-z0-9.\-]/g, '').replace(/\.$/, '');

type Chunk = {words: {w: string; s: number}[]; from: number; to: number};

/** Split each line into short 1-4 word captions, breaking at punctuation. */
const chunksOf = (c: Cue): Chunk[] => {
  const out: Chunk[] = [];
  let cur: {w: string; s: number}[] = [];
  const flush = () => {
    if (cur.length) out.push({words: cur, from: 0, to: 0});
    cur = [];
  };
  c.words.forEach((w) => {
    cur.push({w: w.w, s: c.from + Math.round(w.s * 30)});
    const len = cur.reduce((n, x) => n + x.w.length, 0);
    if (/[,.!?]$/.test(w.w) || cur.length >= 3 || len > 16) flush();
  });
  flush();
  out.forEach((ch, i) => {
    ch.from = ch.words[0].s - 1;
    ch.to = i < out.length - 1 ? out[i + 1].words[0].s - 1 : c.end + 6;
  });
  return out;
};

const CHUNKS = CUES.flatMap((c) => chunksOf(c).map((ch) => ({...ch, who: c.who})));

const stroke = (px: number, color = '#000') => ({
  WebkitTextStroke: `${px}px ${color}`,
  paintOrder: 'stroke fill' as const,
});

export const Subtitles: React.FC<{frame: number; y: number}> = ({frame, y}) => {
  const ch = CHUNKS.find((c) => frame >= c.from && frame < c.to);
  if (!ch) return null;
  const age = frame - ch.from;
  const pop = 0.82 + 0.18 * backOut(age / 5, 2.4);
  return (
    <AbsoluteFill style={{justifyContent: 'flex-start', alignItems: 'center', top: y - 70, pointerEvents: 'none'}}>
      <div
        style={{
          fontFamily: FONT_STACK,
          fontWeight: 900,
          fontSize: 84,
          lineHeight: 1.08,
          textAlign: 'center',
          maxWidth: 960,
          transform: `scale(${pop})`,
          textTransform: 'uppercase',
          letterSpacing: 1,
          filter: 'drop-shadow(0 6px 0 rgba(0,0,0,0.55))',
        }}
      >
        {ch.words.map((w, i) => {
          const key = KEYWORDS.has(norm(w.w));
          // the word being spoken right now gets a small pop
          const next = ch.words[i + 1]?.s ?? ch.to;
          const speaking = frame >= w.s - 1 && frame < next - 1;
          const pop = speaking ? backOut(clamp((frame - w.s + 1) / 4), 2) : 0;
          return (
            <span
              key={i}
              style={{
                color: key ? '#ffd23f' : '#ffffff',
                ...stroke(16),
                marginRight: i < ch.words.length - 1 ? 36 : 0,
                display: 'inline-block',
                transform: `translateY(${-7 * pop}px) scale(${1 + 0.035 * pop})`,
              }}
            >
              {w.w}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ big texts
export type Big = {text: string; from: number; to: number; color: string; size: number; y: number; tilt?: number; glitch?: boolean; sub?: string};

export const BigText: React.FC<{frame: number; item: Big}> = ({frame, item}) => {
  if (frame < item.from || frame >= item.to) return null;
  const age = frame - item.from;
  const out = clamp((item.to - frame) / 6);
  const s = (0.25 + 0.75 * springy(age / 30, 9)) * (0.9 + 0.1 * out);
  const shake = item.glitch && age % 6 < 2 ? (age % 2 ? 8 : -8) : 0;
  const lines = item.text.split('\n');
  return (
    <AbsoluteFill style={{justifyContent: 'flex-start', alignItems: 'center', top: item.y, pointerEvents: 'none'}}>
      <div
        style={{
          fontFamily: FONT_STACK,
          fontWeight: 900,
          fontSize: item.size,
          lineHeight: 0.98,
          textAlign: 'center',
          color: item.color,
          transform: `translateX(${shake}px) scale(${s}) rotate(${item.tilt ?? -4}deg)`,
          opacity: out,
          ...stroke(item.size * 0.16),
          filter: 'drop-shadow(0 10px 0 rgba(0,0,0,0.6))',
          letterSpacing: 2,
          background: 'rgba(8,10,18,0.62)',
          padding: '22px 44px 28px',
          borderRadius: 34,
          textShadow: item.glitch ? `${-6 + (age % 3) * 4}px 0 rgba(0,220,255,0.75), ${6 - (age % 3) * 4}px 0 rgba(255,40,80,0.75)` : undefined,
        }}
      >
        {lines.map((l, i) => (
          <div key={i}>{l}</div>
        ))}
      </div>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ split-screen frame
export const SplitFrame: React.FC<{frame: number; from: number; to: number; timer?: number}> = ({frame, from, to, timer}) => {
  if (frame < from || frame >= to) return null;
  const inK = backOut((frame - from) / 8, 1.6);
  const outK = clamp((to - frame) / 4);
  const label = (txt: string, color: string, top: number) => (
    <div
      style={{
        position: 'absolute',
        left: 36,
        top,
        padding: '10px 26px',
        borderRadius: 18,
        background: color,
        fontFamily: FONT_STACK,
        fontWeight: 900,
        fontSize: 46,
        color: '#fff',
        ...stroke(0),
        transform: `translateX(${(1 - inK) * -400}px)`,
        boxShadow: '0 8px 0 rgba(0,0,0,0.35)',
      }}
    >
      {txt}
    </div>
  );
  return (
    <AbsoluteFill style={{opacity: outK, pointerEvents: 'none'}}>
      <div style={{position: 'absolute', left: 0, right: 0, top: 960 - 7, height: 14, background: '#ffffff', boxShadow: '0 0 24px rgba(0,0,0,0.6)', transform: `scaleX(${inK})`}} />
      {label('AI', '#1b8fe6', 40)}
      {label('HANK', '#2f9a44', 1000)}
      {timer !== undefined ? (
        <div
          style={{
            position: 'absolute',
            left: '50%',
            top: 960 - 60,
            width: 220,
            marginLeft: -110,
            height: 120,
            borderRadius: 60,
            background: '#11151d',
            border: '8px solid #fff',
            fontFamily: FONT_STACK,
            fontWeight: 900,
            fontSize: 64,
            color: timer <= 3 ? '#ff5b5b' : '#ffd23f',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            transform: `scale(${inK})`,
          }}
        >
          0:{String(Math.max(0, timer)).padStart(2, '0')}
        </div>
      ) : null}
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ transitions
export const Dip: React.FC<{frame: number; at: number; len?: number; color?: string}> = ({frame, at, len = 8, color = '#000'}) => {
  const d = Math.abs(frame - at);
  if (d > len) return null;
  return <AbsoluteFill style={{background: color, opacity: 1 - d / len, pointerEvents: 'none'}} />;
};

export const Flash: React.FC<{frame: number; at: number; len?: number; strength?: number}> = ({frame, at, len = 6, strength = 0.85}) => {
  if (frame < at || frame > at + len) return null;
  return <AbsoluteFill style={{background: '#fff', opacity: strength * (1 - (frame - at) / len), pointerEvents: 'none'}} />;
};

export const Vignette: React.FC<{amount: number}> = ({amount}) =>
  amount <= 0.01 ? null : (
    <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 45%, rgba(0,0,0,0.85) 100%)', opacity: amount, pointerEvents: 'none'}} />
  );

export const TheEnd: React.FC<{frame: number; from: number}> = ({frame, from}) => {
  if (frame < from) return null;
  const age = frame - from;
  const s = 0.3 + 0.7 * springy(age / 30, 8);
  return (
    <AbsoluteFill style={{justifyContent: 'flex-start', alignItems: 'center', top: 1420, pointerEvents: 'none'}}>
      <div
        style={{
          fontFamily: FONT_STACK,
          fontWeight: 900,
          fontSize: 190,
          color: '#ffffff',
          ...stroke(30),
          transform: `scale(${s}) rotate(-3deg)`,
          letterSpacing: 6,
          filter: 'drop-shadow(0 14px 0 rgba(0,0,0,0.6))',
        }}
      >
        THE <span style={{color: '#ffd23f'}}>END</span>
      </div>
    </AbsoluteFill>
  );
};
