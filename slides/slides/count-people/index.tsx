import { type DesignSystem, type Page, type SlideMeta, useSlidePageNumber } from '@open-slide/core';
import type { CSSProperties, ReactNode } from 'react';

export const design: DesignSystem = {
  palette: { bg: '#ffffff', text: '#222733', accent: '#5b1121' },
  fonts: {
    display: 'Roboto, system-ui, sans-serif',
    body: 'Roboto, system-ui, sans-serif',
  },
  typeScale: { hero: 120, body: 34 },
  radius: 16,
};

// Material Design v2 roles filled with the brand palette; background, text and primary live in `design`.
const secondary = '#eb6737'; // orange: bars and large marks only (3.2:1 on white)
const highlight = '#f1c232'; // mustard: chips and highlights, never text on white
const outline = '#b1b1b2';
const surface = '#f4f4f4';
const soft = 'rgba(34, 39, 51, 0.72)';
const PAD = 104;

// The course asks for Roboto in every text; Space Grotesk is only the project's wordmark.
const FONT_STYLE_ID = 'osd-webfont-count-people';
const fontCss = `
@font-face { font-family: 'Roboto'; font-weight: 400; font-style: normal; font-display: block;
  src: url('${new URL('./assets/fonts/Roboto-Regular.ttf', import.meta.url).href}') format('truetype'); }
@font-face { font-family: 'Roboto'; font-weight: 700; font-style: normal; font-display: block;
  src: url('${new URL('./assets/fonts/Roboto-Bold.ttf', import.meta.url).href}') format('truetype'); }
@font-face { font-family: 'Space Grotesk'; font-weight: 700; font-style: normal; font-display: block;
  src: url('${new URL('./assets/fonts/SpaceGrotesk-Bold.woff2', import.meta.url).href}') format('woff2'); }
`;
if (typeof document !== 'undefined') {
  let style = document.getElementById(FONT_STYLE_ID);
  if (!style) {
    style = document.createElement('style');
    style.id = FONT_STYLE_ID;
    document.head.appendChild(style);
  }
  if (style.textContent !== fontCss) style.textContent = fontCss;
}

// Every number in the deck comes from here. Source: docs/experimentos.md (Dados, Calibração, Resultados),
// which reads results/<método>/evaluation/test_runs.csv and test_views.csv.
const N = {
  // The 6 complete test cycles: 01/10 (3, near-empty room), 22/10 20h27 and 20h32, 26/11 20h06.
  test: {
    naive: { mae: 29.5 },
    yoloPretune: { mae: 7.2, f1: 0.88 },
    yolo: { mae: 2.5, f1: 0.93 },
    qwen4b: { mae: 31.7, f1: 0.68 },
    qwen27b: { mae: 13.7, f1: 0.74 },
    yoloQwen4b: { mae: 2.2, f1: 0.93 },
    yoloQwen27b: { mae: 2.3, f1: 0.93 },
  },
  f1PerView: {
    yoloPretune: [0.94, 0.82, 0.91, 0.96, 0.94, 0.89, 0.53, 0.89, 0.87, 0.88, 0.88, 0.83],
    yolo: [0.97, 0.91, 0.88, 0.94, 0.84, 0.91, 1.0, 1.0, 0.97, 0.96, 0.89, 0.89],
    qwen27b: [0.78, 0.65, 0.48, 0.69, 0.55, 0.25, 0.0, 0.4, 0.76, 0.8, 0.81, 0.8],
    yoloQwen4b: [0.97, 0.91, 0.88, 0.91, 0.83, 0.91, 1.0, 1.0, 0.98, 0.96, 0.88, 0.89],
  },
  groundTruth: { dev1943: 121, dev2001: 129, test2027: 124, test2032: 125, standing2032: 28, test2006: 111 },
  missedAt2032: { min: 20, max: 22 },
  calibration: { pairs: 15, errMin: 1.3, errMax: 2.0, matrices: 132, cycles: 7 },
  // 26/11, no ground truth: people per cycle. Source: results/yolo/room_counts.csv and
  // results/yolo_qwen4b_ollama/totals.csv. Minutes after 19h00.
  meeting2611: {
    minutes: [3, 24, 28, 40, 47, 54, 66, 69, 75, 91, 92, 93, 95],
    yolo: [5, 32, 58, 92, 105, 109, 111, 114, 108, 92, 82, 51, 28],
    yoloQwen4b: [5, 32, 59, 94, 106, 111, 112, 117, 110, 93, 81, 51, 28],
    approved4b: { kept: 1513, of: 1516 },
  },
};

const dec = (v: number, digits: number) => v.toFixed(digits).replace('.', ',');
const signed = (v: number) => (v > 0 ? `+${v}` : v < 0 ? `−${-v}` : '0');

const fill: CSSProperties = {
  width: '100%',
  height: '100%',
  boxSizing: 'border-box',
  fontFamily: 'var(--osd-font-body)',
  position: 'relative',
  display: 'flex',
  flexDirection: 'column',
};

type ChipTone = 'highlight' | 'primary' | 'outline';
const chipTones: Record<ChipTone, CSSProperties> = {
  highlight: { background: highlight, color: 'var(--osd-accent)' },
  primary: { background: 'var(--osd-accent)', color: '#ffffff' },
  outline: { border: '2px solid var(--osd-accent)', color: 'var(--osd-accent)' },
};

const Chip = ({ children, tone = 'highlight', size = 24 }: { children: ReactNode; tone?: ChipTone; size?: number }) => (
  <span
    style={{
      display: 'inline-flex',
      alignItems: 'center',
      borderRadius: 999,
      padding: '8px 24px',
      fontSize: size,
      fontWeight: 700,
      lineHeight: 1.2,
      letterSpacing: '0.04em',
      whiteSpace: 'nowrap',
      ...chipTones[tone],
    }}
  >
    {children}
  </span>
);

const Wordmark = ({ size }: { size: number | string }) => (
  <div
    style={{
      fontFamily: '"Space Grotesk", Roboto, sans-serif',
      fontWeight: 700,
      fontSize: size,
      lineHeight: 1.05,
      letterSpacing: '-0.02em',
      color: '#ffffff',
    }}
  >
    count-people<span style={{ color: highlight }}>_</span>
  </div>
);

// A switched-on toggle pill, the palette's signature shape.
const Toggle = () => (
  <div
    style={{
      width: 192,
      height: 88,
      borderRadius: 999,
      border: '6px solid #ffffff',
      boxSizing: 'border-box',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'flex-end',
      padding: 10,
    }}
  >
    <div style={{ width: 56, height: 56, borderRadius: 999, background: highlight }} />
  </div>
);

const Footer = () => {
  const { current, total } = useSlidePageNumber();
  return (
    <div
      style={{
        position: 'absolute',
        left: PAD,
        right: PAD,
        bottom: 40,
        paddingTop: 16,
        borderTop: `2px solid ${surface}`,
        display: 'flex',
        justifyContent: 'space-between',
        fontSize: 22,
        color: soft,
      }}
    >
      <span>count-people · Visão Computacional · UFSC 2026.2</span>
      <span style={{ fontWeight: 700, color: 'var(--osd-accent)' }}>
        {String(current).padStart(2, '0')} / {String(total).padStart(2, '0')}
      </span>
    </div>
  );
};

const Slide = ({ eyebrow, title, children }: { eyebrow: string; title: string; children: ReactNode }) => (
  <div style={{ ...fill, padding: `96px ${PAD}px 120px`, background: 'var(--osd-bg)', color: 'var(--osd-text)' }}>
    <div style={{ display: 'flex' }}>
      <Chip>{eyebrow}</Chip>
    </div>
    <h2
      style={{
        fontFamily: 'var(--osd-font-display)',
        fontSize: 60,
        fontWeight: 700,
        lineHeight: 1.15,
        margin: '24px 0 0',
      }}
    >
      {title}
    </h2>
    <div style={{ flex: 1, minHeight: 0, marginTop: 48, display: 'flex', flexDirection: 'column' }}>{children}</div>
    <Footer />
  </div>
);

const Card = ({ children, style }: { children: ReactNode; style?: CSSProperties }) => (
  <div
    style={{
      border: `2px solid ${outline}`,
      borderRadius: 'var(--osd-radius)',
      padding: 40,
      boxSizing: 'border-box',
      background: '#ffffff',
      ...style,
    }}
  >
    {children}
  </div>
);

const Bullets = ({ children, gap = 24 }: { children: ReactNode; gap?: number }) => (
  <ul style={{ listStyle: 'none', margin: 0, padding: 0, display: 'flex', flexDirection: 'column', gap }}>{children}</ul>
);

const Bullet = ({ children, size = 34 }: { children: ReactNode; size?: number }) => (
  <li style={{ display: 'flex', alignItems: 'flex-start', gap: 24, fontSize: size, lineHeight: 1.45 }}>
    <span
      style={{
        width: 14,
        height: 14,
        flex: 'none',
        marginTop: 'calc((1.45em - 14px) / 2)',
        borderRadius: 999,
        background: 'var(--osd-accent)',
      }}
    />
    <span>{children}</span>
  </li>
);

const Numbered = ({ n, children, size = 34 }: { n: number; children: ReactNode; size?: number }) => (
  <div style={{ display: 'flex', alignItems: 'center', gap: 32, fontSize: size, lineHeight: 1.4 }}>
    <span
      style={{
        width: 64,
        height: 64,
        flex: 'none',
        borderRadius: 999,
        background: 'var(--osd-accent)',
        color: '#ffffff',
        fontSize: 30,
        fontWeight: 700,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
      }}
    >
      {n}
    </span>
    <span>{children}</span>
  </div>
);

// ---------- 01 · capa ----------

const Cover: Page = () => (
  <div style={{ ...fill, padding: `${PAD}px`, background: 'var(--osd-accent)', color: '#ffffff' }}>
    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
      <Chip>TRABALHO FINAL</Chip>
      <Toggle />
    </div>
    <div style={{ marginTop: 64 }}>
      <Wordmark size="var(--osd-size-hero)" />
    </div>
    <h1 style={{ fontSize: 64, fontWeight: 700, lineHeight: 1.15, margin: '40px 0 0', maxWidth: 1400 }}>
      Contando pessoas num auditório com uma câmera PTZ
    </h1>
    <p style={{ fontSize: 36, lineHeight: 1.4, margin: '24px 0 0', color: 'rgba(255, 255, 255, 0.85)' }}>
      YOLO, modelos multimodais e homografias entre vistas
    </p>
    <div style={{ marginTop: 'auto', display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end' }}>
      <div
        style={{ display: 'grid', gridTemplateColumns: 'auto auto', columnGap: 64, rowGap: 8, fontSize: 30, lineHeight: 1.4 }}
      >
        <span>Anderson Simioni Assunção</span>
        <span>Francisco Bortolanza</span>
        <span>João Pedro Schmidt Cordeiro</span>
        <span>Leonardo Fonseca Franchini</span>
      </div>
      <div style={{ fontSize: 26, fontWeight: 700, color: highlight }}>Visão Computacional · INE410159 · UFSC · 2026.2</div>
    </div>
  </div>
);

// ---------- 02 · problema ----------

const Problem: Page = () => (
  <Slide eyebrow="O PROBLEMA" title="Quantas pessoas há no auditório agora?">
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 560px', gap: 64, alignItems: 'start' }}>
      <Bullets gap={32}>
        <Bullet>A câmera PTZ do auditório já filma a plateia</Bullet>
        <Bullet>12 vistas fixas cobrem a sala e se sobrepõem</Bullet>
        <Bullet>Quem aparece em duas vistas seria contado duas vezes</Bullet>
        <Bullet>Gente sentada e em pé, numa sala cheia</Bullet>
      </Bullets>
      <Card style={{ background: surface, border: 'none' }}>
        <Chip tone="primary">OBJETIVO</Chip>
        <p style={{ fontSize: 34, lineHeight: 1.45, margin: '24px 0 0' }}>
          Contar cada pessoa visível uma vez, a partir das 12 imagens de um ciclo da câmera, sem instalar nada novo.
        </p>
      </Card>
    </div>
  </Slide>
);

// ---------- 03 · câmera e vistas ----------

const ViewTile = ({ letter, wide }: { letter: string; wide?: boolean }) => (
  <div
    style={{
      width: 200,
      height: 112,
      borderRadius: 12,
      boxSizing: 'border-box',
      border: '3px solid var(--osd-accent)',
      background: wide ? 'var(--osd-accent)' : '#ffffff',
      color: wide ? '#ffffff' : 'var(--osd-accent)',
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
    }}
  >
    <span style={{ fontSize: 44, fontWeight: 700, lineHeight: 1 }}>{letter}</span>
    <span style={{ fontSize: 20, marginTop: 8 }}>{wide ? 'ampla' : 'close-up'}</span>
  </div>
);

const Camera: Page = () => (
  <Slide eyebrow="DADOS" title="Uma câmera, 12 vistas fixas">
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 848px', gap: 64, alignItems: 'start' }}>
      <Bullets gap={32}>
        <Bullet>PTZ ao lado do palco, voltada para a plateia</Bullet>
        <Bullet>Presets COUNT_A a COUNT_L</Bullet>
        <Bullet>Um ciclo: as 12 vistas em 1920×1080</Bullet>
        <Bullet>Cada preset é chamado duas vezes, para o foco</Bullet>
      </Bullets>
      <div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 200px)', gap: 16 }}>
          <ViewTile letter="A" wide />
          <ViewTile letter="B" />
          <ViewTile letter="C" />
          <ViewTile letter="D" />
          <ViewTile letter="E" />
          <ViewTile letter="F" />
          <ViewTile letter="G" />
          <ViewTile letter="H" />
          <ViewTile letter="I" wide />
          <ViewTile letter="J" wide />
          <ViewTile letter="K" wide />
          <ViewTile letter="L" wide />
        </div>
        <p style={{ fontSize: 26, lineHeight: 1.4, color: soft, margin: '32px 0 0' }}>
          5 vistas amplas e 7 close-ups de blocos de assentos
        </p>
      </div>
    </div>
  </Slide>
);

// ---------- 04 · homografia ----------

// Heads in the wide view; the 4×2 inside the dashed box are the ones the close-up shows, 3× larger.
const wideHeads = Array.from({ length: 5 }, (_, i) =>
  Array.from({ length: 10 }, (_, j) => ({ x: 60 + j * 40, y: 110 + i * 36 })),
).flat();
const closeHeads = [88, 196].flatMap((y) => [590, 710, 830, 950].map((x) => ({ x, y })));

const HomographyDiagram = () => (
  <svg viewBox="0 -70 1000 440" width={1040} height={458} style={{ display: 'block' }}>
    <defs>
      <marker id="cp-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">
        <path d="M0,0 L10,5 L0,10 z" fill={design.palette.accent} />
      </marker>
    </defs>
    <rect x={20} y={60} width={420} height={236} rx={12} fill={surface} stroke={design.palette.accent} strokeWidth={4} />
    <rect x={560} y={40} width={420} height={237} rx={12} fill={surface} stroke={design.palette.accent} strokeWidth={4} />
    {wideHeads.map((h) => (
      <circle key={`w${h.x}-${h.y}`} cx={h.x} cy={h.y} r={6} fill="rgba(34, 39, 51, 0.35)" />
    ))}
    {closeHeads.map((h) => (
      <circle key={`c${h.x}-${h.y}`} cx={h.x} cy={h.y} r={18} fill="rgba(34, 39, 51, 0.35)" />
    ))}
    <rect x={250} y={130} width={140} height={79} fill="none" stroke={design.palette.accent} strokeWidth={3} strokeDasharray="8 6" />
    <line x1={390} y1={130} x2={560} y2={40} stroke={outline} strokeWidth={2} strokeDasharray="6 6" />
    <line x1={390} y1={209} x2={560} y2={277} stroke={outline} strokeWidth={2} strokeDasharray="6 6" />
    <circle cx={300} cy={182} r={10} fill={secondary} />
    <circle cx={710} cy={196} r={22} fill={secondary} />
    <path
      d="M 300 168 C 380 -40, 640 -40, 706 168"
      fill="none"
      stroke={design.palette.accent}
      strokeWidth={4}
      markerEnd="url(#cp-arrow)"
    />
    <text x={503} y={-22} textAnchor="middle" fontSize={34} fontWeight={700} fill={design.palette.accent}>
      H(A→B)
    </text>
    <text x={230} y={340} textAnchor="middle" fontSize={26} fill={design.palette.text}>
      Vista A · ampla
    </text>
    <text x={770} y={340} textAnchor="middle" fontSize={26} fill={design.palette.text}>
      Vista B · close-up
    </text>
  </svg>
);

const Homography: Page = () => (
  <Slide eyebrow="MÉTODO" title="A câmera só gira: uma homografia liga as vistas">
    <div style={{ display: 'grid', gridTemplateColumns: '1040px 1fr', gap: 64, alignItems: 'start' }}>
      <div>
        <HomographyDiagram />
        <div style={{ marginTop: 24, fontSize: 48, fontWeight: 700, color: 'var(--osd-accent)' }}>
          H(A→B) = K<sub>B</sub> · R(A→B) · K<sub>A</sub>
          <sup>−1</sup>
        </div>
        <p style={{ fontSize: 26, color: soft, margin: '8px 0 0' }}>R: rotação entre as vistas (pan e tilt) · K: zoom de cada vista</p>
      </div>
      <Bullets gap={32}>
        <Bullet size={28}>Vale em qualquer profundidade</Bullet>
        <Bullet size={28}>Estimada das imagens: SIFT + RANSAC</Bullet>
        <Bullet size={28}>
          Somando {N.calibration.cycles} ciclos: {N.calibration.pairs} pares diretos
        </Bullet>
        <Bullet size={28}>
          Erro mediano de {dec(N.calibration.errMin, 1)} a {dec(N.calibration.errMax, 1)} px
        </Bullet>
        <Bullet size={28}>{N.calibration.matrices} matrizes, encadeando os pares</Bullet>
      </Bullets>
    </div>
  </Slide>
);

// ---------- 05 · pipeline ----------

const Stage = ({ title, detail, hot }: { title: string; detail: ReactNode; hot?: boolean }) => (
  <div
    style={{
      width: 296,
      height: 232,
      boxSizing: 'border-box',
      borderRadius: 'var(--osd-radius)',
      border: hot ? 'none' : `2px solid ${outline}`,
      background: hot ? highlight : '#ffffff',
      padding: 32,
      display: 'flex',
      flexDirection: 'column',
      justifyContent: 'center',
    }}
  >
    <div style={{ fontSize: 32, fontWeight: 700, lineHeight: 1.2, color: 'var(--osd-accent)' }}>{title}</div>
    <div style={{ fontSize: 24, lineHeight: 1.4, marginTop: 16 }}>{detail}</div>
  </div>
);

const FlowArrow = () => (
  <svg width={56} height={40} viewBox="0 0 56 40" style={{ flex: 'none' }}>
    <path d="M4 20 H44 M34 8 L48 20 L34 32" fill="none" stroke={design.palette.accent} strokeWidth={5} strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

const Pipeline: Page = () => (
  <Slide eyebrow="MÉTODO" title="O mesmo pipeline para os três experimentos">
    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
      <Stage title="12 imagens" detail="um ciclo da câmera" />
      <FlowArrow />
      <Stage
        title="Detecção"
        detail={
          <>
            YOLO
            <br />
            Qwen
            <br />
            YOLO + Qwen
          </>
        }
        hot
      />
      <FlowArrow />
      <Stage title="detections.csv" detail="caixa, ponto-âncora e score" />
      <FlowArrow />
      <Stage title="Deduplicação" detail="homografias entre as vistas" />
      <FlowArrow />
      <Stage title="Total" detail="pessoas no ciclo" />
    </div>
    <Card style={{ marginTop: 64, background: surface, border: 'none' }}>
      <p style={{ fontSize: 34, lineHeight: 1.45, margin: 0 }}>
        Só a detecção muda. Deduplicação, gabarito e métricas são os mesmos para todos, então a diferença entre os resultados
        vem do detector.
      </p>
    </Card>
  </Slide>
);

// ---------- 06 · deduplicação ----------

const StepCard = ({ n, children }: { n: number; children: ReactNode }) => (
  <Card style={{ height: 208, display: 'flex', alignItems: 'center' }}>
    <Numbered n={n} size={32}>
      {children}
    </Numbered>
  </Card>
);

const Dedup: Page = () => (
  <Slide eyebrow="MÉTODO" title="Cada pessoa contada uma vez">
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 32 }}>
      <StepCard n={1}>Projeta o ponto-âncora (meio dos ombros ou cabeça) nas outras vistas</StepCard>
      <StepCard n={2}>Caiu perto de uma detecção de lá (até 0,75 × a largura da caixa)? É a mesma pessoa</StepCard>
      <StepCard n={3}>Conta pela vista mais ampliada que também a detectou</StepCard>
      <StepCard n={4}>A menos de 40 px da borda, fica para uma vista que a veja inteira</StepCard>
    </div>
    <p style={{ fontSize: 26, color: soft, margin: '32px 0 0' }}>
      As escolhas são seguidas até uma dona só, para duas vistas não apontarem uma para a outra.
    </p>
  </Slide>
);

// ---------- 07 · gabarito ----------

const CycleRow = ({ when, split, people, tone }: { when: string; split: string; people: string; tone: ChipTone }) => (
  <div
    style={{
      display: 'grid',
      gridTemplateColumns: '240px 280px 1fr',
      alignItems: 'center',
      height: 72,
      borderBottom: `2px solid ${surface}`,
      fontSize: 28,
    }}
  >
    <span style={{ fontWeight: 700 }}>{when}</span>
    <span>
      <Chip tone={tone} size={22}>
        {split}
      </Chip>
    </span>
    <span style={{ textAlign: 'right' }}>{people}</span>
  </div>
);

const GroundTruth: Page = () => (
  <Slide eyebrow="AVALIAÇÃO" title="Gabarito próprio, rotulado do zero">
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 880px', gap: 64, alignItems: 'start' }}>
      <Bullets gap={32}>
        <Bullet size={32}>Um ponto na cabeça de cada pessoa</Bullet>
        <Bullet size={32}>A mesma pessoa ligada entre as vistas</Bullet>
        <Bullet size={32}>Sem as saídas de nenhum método na tela</Bullet>
        <Bullet size={32}>Ajustes só no desenvolvimento</Bullet>
        <Bullet size={32}>Teste rodado uma única vez</Bullet>
      </Bullets>
      <Card style={{ padding: '32px 40px' }}>
        <div style={{ fontSize: 28, fontWeight: 700, color: 'var(--osd-accent)', marginBottom: 8 }}>8 ciclos rotulados de 12 vistas</div>
        <CycleRow when="22/10 19h43" split="desenvolvimento" people={`${N.groundTruth.dev1943} pessoas`} tone="outline" />
        <CycleRow when="22/10 20h01" split="desenvolvimento" people={`${N.groundTruth.dev2001} pessoas`} tone="outline" />
        <CycleRow when="22/10 20h27" split="teste" people={`${N.groundTruth.test2027} pessoas`} tone="primary" />
        <CycleRow
          when="22/10 20h32"
          split="teste"
          people={`${N.groundTruth.test2032} (${N.groundTruth.standing2032} em pé)`}
          tone="primary"
        />
        <CycleRow when="26/11 20h06" split="teste" people={`${N.groundTruth.test2006} pessoas`} tone="primary" />
        <CycleRow when="01/10 · 3 ciclos" split="teste" people="1 a 3 pessoas" tone="primary" />
      </Card>
    </div>
  </Slide>
);

// ---------- 08 · experimentos ----------

const ExperimentCard = ({ name, kind, children }: { name: string; kind: string; children: ReactNode }) => (
  <Card style={{ height: 520, display: 'flex', flexDirection: 'column' }}>
    <div style={{ fontSize: 44, fontWeight: 700, color: 'var(--osd-accent)' }}>{name}</div>
    <div style={{ marginTop: 16 }}>
      <Chip tone="outline" size={22}>
        {kind}
      </Chip>
    </div>
    <div style={{ marginTop: 40 }}>
      <Bullets gap={24}>{children}</Bullets>
    </div>
  </Card>
);

const Experiments: Page = () => (
  <Slide eyebrow="EXPERIMENTOS" title="Três formas de detectar, o resto igual">
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 32 }}>
      <ExperimentCard name="YOLO" kind="detector convolucional">
        <Bullet size={28}>YOLO26m-pose, pré-treinado</Bullet>
        <Bullet size={28}>Imagem inteira + blocos 2×2</Bullet>
        <Bullet size={28}>Blocos 3×3 nas vistas amplas</Bullet>
        <Bullet size={28}>Exige um ponto do rosto</Bullet>
      </ExperimentCard>
      <ExperimentCard name="Qwen sozinho" kind="modelo multimodal">
        <Bullet size={28}>Qwen3.5-4B e Qwen3.8-27B</Bullet>
        <Bullet size={28}>No Ollama da universidade</Bullet>
        <Bullet size={28}>Cada vista em 6 blocos</Bullet>
        <Bullet size={28}>Um ponto por cabeça</Bullet>
      </ExperimentCard>
      <ExperimentCard name="YOLO + Qwen" kind="combinado">
        <Bullet size={28}>YOLO propõe candidatos</Bullet>
        <Bullet size={28}>Confiança ≥ 0,15</Bullet>
        <Bullet size={28}>Qwen: “é uma pessoa?”</Bullet>
        <Bullet size={28}>Fica se P(sim) ≥ 0,5</Bullet>
      </ExperimentCard>
    </div>
  </Slide>
);

// ---------- 09 · resultados ----------

const RESULT_COLS = '1fr 220px 300px';

type Result = { mae: number; f1?: number };

const ResultRow = ({ name, r, best }: { name: string; r: Result; best?: boolean }) => (
  <div
    style={{
      display: 'grid',
      gridTemplateColumns: RESULT_COLS,
      alignItems: 'center',
      height: 64,
      padding: '0 24px',
      borderBottom: `2px solid ${surface}`,
      background: best ? 'rgba(241, 194, 50, 0.35)' : 'transparent',
      fontWeight: best ? 700 : 400,
      fontSize: 30,
    }}
  >
    <span>{name}</span>
    <span style={{ textAlign: 'right' }}>{dec(r.mae, 1)}</span>
    <span style={{ textAlign: 'right' }}>{r.f1 === undefined ? '–' : dec(r.f1, 2)}</span>
  </div>
);

const Results: Page = () => (
  <Slide eyebrow="RESULTADOS" title="Teste: 6 ciclos, de 1 a 125 pessoas">
    <div
      style={{
        display: 'grid',
        gridTemplateColumns: RESULT_COLS,
        alignItems: 'center',
        height: 64,
        padding: '0 24px',
        borderBottom: '3px solid var(--osd-accent)',
        fontSize: 26,
        fontWeight: 700,
        color: 'var(--osd-accent)',
      }}
    >
      <span>Método</span>
      <span style={{ textAlign: 'right' }}>MAE</span>
      <span style={{ textAlign: 'right' }}>F1 por imagem</span>
    </div>
    <ResultRow name="Soma das 12 vistas, sem deduplicar" r={N.test.naive} />
    <ResultRow name="YOLO antes do ajuste" r={N.test.yoloPretune} />
    <ResultRow name="YOLO ajustado" r={N.test.yolo} />
    <ResultRow name="Qwen3.5-4B sozinho" r={N.test.qwen4b} />
    <ResultRow name="Qwen3.8-27B sozinho" r={N.test.qwen27b} />
    <ResultRow name="YOLO + Qwen3.5-4B" r={N.test.yoloQwen4b} best />
    <ResultRow name="YOLO + Qwen3.8-27B" r={N.test.yoloQwen27b} />
    <p style={{ fontSize: 24, color: soft, margin: '24px 0 0' }}>
      Ciclos de 01/10, 22/10 e 26/11, rodados uma vez, com tudo escolhido antes. MAE: erro absoluto médio no total, em pessoas por ciclo. A soma das vistas usa as detecções do YOLO
      ajustado.
    </p>
  </Slide>
);

// ---------- 10 · efeito da deduplicação ----------

const MAE_BAR_MAX = 1200; // px for the largest MAE on this page

const MaeBar = ({ label, mae, color }: { label: string; mae: number; color: string }) => (
  <div>
    <div style={{ fontSize: 30, marginBottom: 16 }}>{label}</div>
    <div style={{ display: 'flex', alignItems: 'center', gap: 32 }}>
      <div style={{ width: (mae / N.test.naive.mae) * MAE_BAR_MAX, height: 88, borderRadius: 12, background: color }} />
      <span style={{ fontSize: 72, fontWeight: 700, color }}>{dec(mae, 1)}</span>
    </div>
  </div>
);

const DedupEffect: Page = () => (
  <Slide eyebrow="RESULTADOS" title="A deduplicação é o que mais pesa">
    <div style={{ display: 'flex', flexDirection: 'column', gap: 64 }}>
      <MaeBar label="Somando as 12 vistas" mae={N.test.naive.mae} color={secondary} />
      <MaeBar label="Contando cada pessoa uma vez (YOLO ajustado)" mae={N.test.yolo.mae} color={design.palette.accent} />
    </div>
    <p style={{ fontSize: 26, color: soft, margin: '64px 0 0' }}>
      MAE no teste, em pessoas por ciclo, com as mesmas detecções: só muda a deduplicação.
    </p>
  </Slide>
);

// ---------- 11 · análise por vista ----------

const VIEWS = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L'];
const HEAT_COLS = '360px repeat(12, 1fr)';

const HeatCell = ({ v }: { v: number }) => (
  <div
    style={{
      height: 64,
      borderRadius: 8,
      boxSizing: 'border-box',
      border: `2px solid ${surface}`,
      background: `rgba(91, 17, 33, ${v})`,
      color: v >= 0.55 ? '#ffffff' : design.palette.text,
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      fontSize: 24,
      fontWeight: 700,
    }}
  >
    {dec(v, 2)}
  </div>
);

const HeatRow = ({ name, values }: { name: string; values: number[] }) => (
  <div style={{ display: 'grid', gridTemplateColumns: HEAT_COLS, gap: 8 }}>
    <div style={{ fontSize: 26, fontWeight: 700, display: 'flex', alignItems: 'center' }}>{name}</div>
    {/* the values live in N, so the 12 cells are mapped instead of written out */}
    {values.map((v, i) => (
      <HeatCell key={VIEWS[i]} v={v} />
    ))}
  </div>
);

const Callout = ({ title, children }: { title: string; children: ReactNode }) => (
  <Card style={{ padding: '24px 32px', background: surface, border: 'none' }}>
    <div style={{ fontSize: 26, fontWeight: 700, color: 'var(--osd-accent)' }}>{title}</div>
    <div style={{ fontSize: 28, lineHeight: 1.4, marginTop: 8 }}>{children}</div>
  </Card>
);

const Analysis: Page = () => (
  <Slide eyebrow="ANÁLISE" title="F1 por vista no teste: onde cada método erra">
    <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
      <div style={{ display: 'grid', gridTemplateColumns: HEAT_COLS, gap: 8, fontSize: 26, fontWeight: 700, color: soft }}>
        <span />
        <span style={{ textAlign: 'center' }}>A</span>
        <span style={{ textAlign: 'center' }}>B</span>
        <span style={{ textAlign: 'center' }}>C</span>
        <span style={{ textAlign: 'center' }}>D</span>
        <span style={{ textAlign: 'center' }}>E</span>
        <span style={{ textAlign: 'center' }}>F</span>
        <span style={{ textAlign: 'center' }}>G</span>
        <span style={{ textAlign: 'center' }}>H</span>
        <span style={{ textAlign: 'center' }}>I</span>
        <span style={{ textAlign: 'center' }}>J</span>
        <span style={{ textAlign: 'center' }}>K</span>
        <span style={{ textAlign: 'center' }}>L</span>
      </div>
      <HeatRow name="YOLO antes do ajuste" values={N.f1PerView.yoloPretune} />
      <HeatRow name="YOLO ajustado" values={N.f1PerView.yolo} />
      <HeatRow name="Qwen3.8-27B sozinho" values={N.f1PerView.qwen27b} />
      <HeatRow name="YOLO + Qwen3.5-4B" values={N.f1PerView.yoloQwen4b} />
    </div>
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 32, marginTop: 40 }}>
      <Callout title="Close-ups F e G">
        O Qwen 27B responde “nenhuma pessoa” mesmo vendo a vista inteira (F1 de {dec(N.f1PerView.qwen27b[5], 2)} e{' '}
        {dec(N.f1PerView.qwen27b[6], 2)}).
      </Callout>
      <Callout title="Gente em pé">
        Às 20h32, com {N.groundTruth.standing2032} pessoas em pé, os métodos com YOLO deixam de contar {N.missedAt2032.min} a{' '}
        {N.missedAt2032.max}.
      </Callout>
    </div>
  </Slide>
);

// ---------- 11b · reunião de 26/11 ----------

const CHART_W = 1700;
const CHART_H = 420;
const yolo2611 = '#a3404f'; // primary-light: passes the CVD check next to the orange, the dark primary does not

const OccupancyLine = ({ values, color, filled }: { values: number[]; color: string; filled: boolean }) => {
  const x = (m: number) => 80 + ((CHART_W - 100) * m) / 100;
  const y = (n: number) => CHART_H - 40 - ((CHART_H - 80) * n) / 120;
  const pts = values.map((n, i) => [x(N.meeting2611.minutes[i]), y(n)] as const);
  return (
    <g>
      <polyline points={pts.map((p) => p.join(',')).join(' ')} fill="none" stroke={color} strokeWidth={4} />
      {pts.map(([px, py], i) => (
        <circle key={i} cx={px} cy={py} r={9} fill={filled ? color : '#ffffff'} stroke={color} strokeWidth={4} />
      ))}
    </g>
  );
};

const LegendItem = ({ color, filled, children }: { color: string; filled: boolean; children: ReactNode }) => (
  <span style={{ display: 'inline-flex', alignItems: 'center', gap: 12, fontSize: 26 }}>
    <svg width={48} height={24}>
      <line x1={0} y1={12} x2={48} y2={12} stroke={color} strokeWidth={4} />
      <circle cx={24} cy={12} r={8} fill={filled ? color : '#ffffff'} stroke={color} strokeWidth={4} />
    </svg>
    {children}
  </span>
);

const Meeting2611: Page = () => {
  const { minutes, yolo, yoloQwen4b } = N.meeting2611;
  const peak = Math.max(...yolo);
  const x = (m: number) => 80 + ((CHART_W - 100) * m) / 100;
  const y = (n: number) => CHART_H - 40 - ((CHART_H - 80) * n) / 120;
  return (
    <Slide eyebrow="REUNIÃO DE 26/11" title="Uma reunião inteira: a sala enche e esvazia">
      <div style={{ display: 'flex', gap: 48 }}>
        <LegendItem color={yolo2611} filled>
          YOLO ajustado
        </LegendItem>
        {yoloQwen4b.length > 0 && (
          <LegendItem color={secondary} filled={false}>
            YOLO + Qwen3.5-4B
          </LegendItem>
        )}
      </div>
      <svg width={CHART_W + 40} height={CHART_H} style={{ marginTop: 16, fontFamily: 'Roboto, sans-serif' }}>
        {[0, 40, 80, 120].map((n) => (
          <g key={n}>
            <line x1={80} x2={CHART_W - 20} y1={y(n)} y2={y(n)} stroke={n === 0 ? outline : surface} strokeWidth={2} />
            <text x={64} y={y(n) + 8} textAnchor="end" fontSize={22} fill={soft}>
              {n}
            </text>
          </g>
        ))}
        {[0, 30, 60, 90].map((m) => (
          <text key={m} x={x(m)} y={CHART_H - 4} textAnchor="middle" fontSize={22} fill={soft}>
            {`${19 + Math.floor(m / 60)}h${m % 60 === 0 ? '00' : '30'}`}
          </text>
        ))}
        <OccupancyLine values={yolo} color={yolo2611} filled />
        {yoloQwen4b.length > 0 && <OccupancyLine values={yoloQwen4b} color={secondary} filled={false} />}
        <text x={x(minutes[yolo.indexOf(peak)])} y={y(peak) - 24} textAnchor="middle" fontSize={26} fontWeight={700} fill="#222733">
          {peak}
        </text>
      </svg>
      <p style={{ fontSize: 26, color: soft, margin: '16px 0 0' }}>
        13 ciclos de 26/11, das 19h03 às 20h35, sem nenhum ajuste novo. O Qwen aprovou {N.meeting2611.approved4b.kept} de {N.meeting2611.approved4b.of}{' '}
        recortes do YOLO.
      </p>
    </Slide>
  );
};

// ---------- 12 · conclusões ----------

const Conclusions: Page = () => (
  <Slide eyebrow="CONCLUSÕES" title="O que os números dizem">
    <div style={{ display: 'flex', flexDirection: 'column', gap: 32 }}>
      <Numbered n={1}>
        A deduplicação entre vistas é o que mais pesa: o erro cai de {dec(N.test.naive.mae, 1)} para{' '}
        {dec(N.test.yolo.mae, 1)}
      </Numbered>
      <Numbered n={2}>
        O YOLO ajustado é o melhor custo-benefício: MAE de {dec(N.test.yolo.mae, 1)} (era {dec(N.test.yoloPretune.mae, 1)})
      </Numbered>
      <Numbered n={3}>O multimodal sozinho perde para o YOLO, mesmo com 27B</Numbered>
      <Numbered n={4}>
        YOLO + Qwen empata com o YOLO: MAE de {dec(N.test.yoloQwen4b.mae, 1)} e {dec(N.test.yoloQwen27b.mae, 1)} contra{' '}
        {dec(N.test.yolo.mae, 1)}
      </Numbered>
      <Numbered n={5}>O erro que sobra é gente em pé</Numbered>
    </div>
  </Slide>
);

// ---------- 13 · limitações ----------

const Limitations: Page = () => (
  <Slide eyebrow="LIMITAÇÕES" title="O que estes números não mostram">
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 520px', gap: 64, alignItems: 'start' }}>
      <Bullets gap={24}>
        <Bullet size={32}>Quase tudo de uma reunião: 26/11 confirma, mas é um ciclo só</Bullet>
        <Bullet size={32}>Só 6 ciclos de teste: 1 ou 2 pessoas de diferença é ruído</Bullet>
        <Bullet size={32}>Um anotador por ciclo: o erro humano não foi medido</Bullet>
        <Bullet size={32}>Nenhum ciclo de desenvolvimento tem gente em pé marcada</Bullet>
        <Bullet size={32}>O gabarito só tem quem aparece em alguma vista</Bullet>
      </Bullets>
      <Card style={{ background: surface, border: 'none' }}>
        <Chip tone="primary">PRÓXIMO PASSO</Chip>
        <p style={{ fontSize: 30, lineHeight: 1.45, margin: '24px 0 0' }}>
          Rotular os outros 12 ciclos de 26/11, já capturados, e ampliar o teste em outra reunião.
        </p>
      </Card>
    </div>
  </Slide>
);

// ---------- 14 · como usar ----------

const CmdRow = ({ step, cmd, note }: { step: string; cmd: string; note: string }) => (
  <div style={{ display: 'grid', gridTemplateColumns: '232px 1fr', gap: 32, alignItems: 'center' }}>
    <div>
      <Chip tone="primary" size={24}>
        {step}
      </Chip>
    </div>
    <div style={{ background: surface, borderRadius: 12, padding: '16px 32px' }}>
      <div style={{ fontSize: 28, fontWeight: 700, lineHeight: 1.3 }}>{cmd}</div>
      <div style={{ fontSize: 22, color: soft, lineHeight: 1.3, marginTop: 4 }}>{note}</div>
    </div>
  </div>
);

const Usage: Page = () => (
  <Slide eyebrow="CÓDIGO" title="Do snapshot à contagem">
    <div style={{ display: 'flex', flexDirection: 'column', gap: 24 }}>
      <CmdRow step="Capturar" cmd="python3 capture_presets.py" note="as 12 vistas → snapshots/<ciclo>/" />
      <CmdRow step="YOLO" cmd="python -X utf8 occupancy/yolo/count_room.py" note="detecta, deduplica e conta cada ciclo" />
      <CmdRow step="Qwen" cmd="python -X utf8 occupancy/multimodal/verify.py" note="YOLO + Qwen, com OLLAMA_URL no .env" />
      <CmdRow
        step="Deduplicar"
        cmd="python -X utf8 occupancy/dedup.py results/yolo_qwen_ollama"
        note="conta cada pessoa uma vez"
      />
      <CmdRow
        step="Avaliar"
        cmd="python -X utf8 evaluation/evaluate.py results/yolo --split test"
        note="MAE, F1 por vista e pessoas contadas 0, 1 ou 2+ vezes"
      />
    </div>
  </Slide>
);

// ---------- 15 · IA generativa ----------

const GenAI: Page = () => (
  <Slide eyebrow="IA GENERATIVA" title="Uso de IA generativa">
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 600px', gap: 64, alignItems: 'start' }}>
      <div>
        <p style={{ fontSize: 32, lineHeight: 1.45, margin: 0 }}>
          <b>Claude Code</b> (Anthropic), com os modelos Claude Opus 5.5 e Claude Sonnet 5.5. Usado em:
        </p>
        <div style={{ marginTop: 32 }}>
          <Bullets gap={24}>
            <Bullet size={30}>Código da captura, da deduplicação, da avaliação e do rotulador</Bullet>
            <Bullet size={30}>Ajustes do YOLO e cliente do Ollama</Bullet>
            <Bullet size={30}>Levantamento dos comandos da câmera</Bullet>
            <Bullet size={30}>Documentação, mensagens de commit e rascunho destes slides</Bullet>
          </Bullets>
        </div>
        <p style={{ fontSize: 30, lineHeight: 1.45, margin: '32px 0 0', fontWeight: 700 }}>
          O gabarito foi rotulado à mão pela equipe.
        </p>
      </div>
      <Card style={{ background: surface, border: 'none' }}>
        <Chip tone="primary">CÓDIGO GERADO</Chip>
        <p style={{ fontSize: 30, lineHeight: 1.45, margin: '24px 0 0' }}>
          A explicação de cada arquivo está no relatório, e cada integrante explica o código da própria parte.
        </p>
      </Card>
    </div>
  </Slide>
);

// ---------- 16 · encerramento ----------

const LinkRow = ({ label, children }: { label: string; children: ReactNode }) => (
  <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
    <span style={{ fontSize: 26, fontWeight: 700, color: highlight, letterSpacing: '0.04em' }}>{label}</span>
    <span style={{ fontSize: 44, fontWeight: 700 }}>{children}</span>
  </div>
);

const Closing: Page = () => (
  <div style={{ ...fill, padding: `${PAD}px`, background: 'var(--osd-accent)', color: '#ffffff' }}>
    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
      <Wordmark size={96} />
      <Toggle />
    </div>
    <div style={{ fontSize: 88, fontWeight: 700, marginTop: 96 }}>Obrigado!</div>
    <div style={{ marginTop: 'auto', display: 'flex', flexDirection: 'column', gap: 48 }}>
      <LinkRow label="VÍDEO NO YOUTUBE">https://youtu.be/1TfBZCvtDVU</LinkRow>
      <LinkRow label="CÓDIGO NO GITHUB">https://github.com/jcconnects/count-people</LinkRow>
    </div>
  </div>
);

// ---------- divisórias: uma por apresentador ----------

const PartDivider = ({ n, title, presenter }: { n: number; title: string; presenter: string }) => (
  <div style={{ ...fill, padding: `${PAD}px`, background: 'var(--osd-accent)', color: '#ffffff' }}>
    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
      <Chip>PARTE {n} DE 4</Chip>
      <Toggle />
    </div>
    <div style={{ fontSize: 88, fontWeight: 700, lineHeight: 1.15, margin: 'auto 0' }}>{title}</div>
    <LinkRow label="APRESENTAÇÃO">{presenter}</LinkRow>
  </div>
);

const Part1: Page = () => <PartDivider n={1} title="O problema, a câmera e a homografia" presenter="João Pedro Schmidt Cordeiro" />;
const Part2: Page = () => <PartDivider n={2} title="Pipeline, deduplicação e gabarito" presenter="Leonardo Fonseca Franchini" />;
const Part3: Page = () => <PartDivider n={3} title="Experimentos e resultados" presenter="Anderson Simioni Assunção" />;
const Part4: Page = () => <PartDivider n={4} title="Análise, conclusões e código" presenter="Francisco Bortolanza" />;

export const meta: SlideMeta = {
  title: 'count-people · Visão Computacional',
  createdAt: '2026-11-27T19:25:31.441Z',
};

export default [
  Cover,
  Part1,
  Problem,
  Camera,
  Homography,
  Part2,
  Pipeline,
  Dedup,
  GroundTruth,
  Part3,
  Experiments,
  Results,
  DedupEffect,
  Part4,
  Analysis,
  Meeting2611,
  Conclusions,
  Limitations,
  Usage,
  GenAI,
  Closing,
] satisfies Page[];

// Speaker notes, index-aligned with the page array above (undefined = page without notes).
export const notes: (string | undefined)[] = [
  `Somos Anderson, Francisco, João Pedro e Leonardo. Este é o count-people: contar quantas pessoas há no auditório usando a câmera que já está lá.
Vamos mostrar como contar cada pessoa uma vez só, mesmo vista por várias imagens, e comparar um detector clássico com modelos multimodais nessa tarefa.
São quatro partes, e cada um apresenta o que fez.`, // Cover
  `Eu sou o João Pedro. Começo pelo problema, pela câmera e pela ideia que liga as 12 vistas.`, // Part1
  `A pergunta é simples: quantas pessoas há no auditório agora?
A sala já tem uma câmera PTZ, que filma os eventos. Queremos responder com ela, sem instalar nada.
O problema é que nenhuma vista mostra a plateia inteira com resolução: no fundo, numa vista ampla, uma pessoa tem 40 a 80 pixels.
Então a câmera passa por 12 vistas, e elas se sobrepõem. Quem aparece em duas vistas seria contado duas vezes.
O objetivo é contar cada pessoa visível uma vez, sentada ou em pé.`, // Problem
  `A câmera fica ao lado do palco, voltada para a plateia. Ela não informa a própria posição, então salvamos 12 presets, de COUNT_A a COUNT_L.
Cinco são vistas amplas, que pegam a plateia de longe; sete são close-ups de blocos de assentos.
A captura chama cada preset duas vezes, porque com uma só a imagem pode ficar fora de foco, e espera a imagem parar de mudar, olhando o tamanho do JPEG.
Um ciclo das 12 vistas leva uns 55 segundos.
E a câmera é do auditório: antes de capturar, conferimos se não há evento, e depois a devolvemos.`, // Camera
  `A ideia que destrava tudo: a câmera não anda, só gira e dá zoom em torno do próprio centro.
Por isso não existe paralaxe, e uma matriz 3×3 leva qualquer pixel de uma vista ao mesmo ponto da sala na outra, em qualquer profundidade.
Não lemos nada da câmera: estimamos a matriz das próprias fotos, com SIFT e RANSAC.
O truque foi somar os casamentos dos 7 ciclos. Parede e cadeira casam em todos; quem se mexeu, em um só. Com um ciclo, metade dos pares era instável.
Conferência sem gabarito: a mesma pessoa projetada cai a 4 a 6 px dela mesma na outra vista.
Com as homografias prontas, passo para o Leonardo, que mostra o pipeline montado sobre elas.`, // Homography
  `Eu sou o Leonardo. Mostro o pipeline, como cada pessoa é contada uma vez só e como montamos o gabarito.`, // Part2
  `Este é o pipeline, igual para os três experimentos.
Entram as 12 imagens de um ciclo. Um método de detecção acha as pessoas em cada vista e escreve sempre o mesmo arquivo, o detections.csv, com a caixa, um ponto-âncora e um score.
A deduplicação lê só esse arquivo e devolve o total.
Como só a detecção muda, qualquer diferença entre os resultados vem do detector, e a comparação é justa.`, // Pipeline
  `Aqui as 12 vistas viram um número só.
Cada pessoa tem um ponto-âncora, o meio dos ombros no YOLO. Só esse ponto é projetado, porque a caixa muda de forma entre ângulos.
Se ele cai perto de uma detecção da outra vista, é a mesma pessoa, e quem conta é a vista mais ampliada que também a viu.
Se essa vista não a viu, por oclusão, conta quem viu. Assim ninguém some na passagem.
Sem isso, somar as vistas contava quase metade das pessoas duas vezes.`, // Dedup
  `Para comparar métodos, precisávamos saber quantas pessoas havia de fato. Fizemos um rotulador próprio, que roda só na máquina de quem rotula.
Em cada vista, marcamos um ponto na cabeça de cada pessoa. Quem já foi marcado em outra vista aparece como fantasma, projetado pela mesma homografia, e um clique liga os dois pontos à mesma pessoa.
Rotulamos do zero, sem as saídas de nenhum método na tela, para o gabarito não favorecer ninguém. Contamos toda pessoa visível, sentada ou em pé.
São 8 ciclos de 12 vistas, com 950 cabeças marcadas à mão: 2 para desenvolvimento, onde escolhemos tudo; os outros 6 para teste, rodado uma vez só no fim: 3 com a sala quase vazia, 2 da mesma reunião e 1 de outra reunião, 26/11, rotulado com tudo já congelado.
Com o gabarito pronto, passo para o Anderson, que apresenta os detectores e os resultados.`, // GroundTruth
  `Eu sou o Anderson. Apresento os três detectores que comparamos e os resultados do teste.`, // Part3
  `Começo pelo YOLO, o detector convolucional: YOLO26m-pose pré-treinado, sem nenhum treino nosso. Roda local numa GPU de 6 GB.
Olha cada vista inteira e em blocos, porque no fundo da sala uma pessoa tem 40 a 80 px.
A primeira versão contava a mais: caixas repetidas e pedaços de corpo cortados pela borda. Exigir um ponto do rosto e descartar o que o bloco corta resolveu; no desenvolvimento, o erro médio caiu de 7 para 1 pessoa por ciclo.
Os outros dois experimentos só trocam esta etapa; deduplicação e avaliação são as mesmas.
No segundo, o Qwen sozinho: um modelo multimodal, em dois tamanhos, 4B e 27B, no servidor Ollama da universidade, para nenhuma imagem sair dela. Cada vista vai em 6 blocos, e pedimos um ponto na cabeça de cada pessoa.
No terceiro, os dois juntos: o YOLO propõe candidatos com confiança mais baixa, 0,15, e o Qwen olha cada recorte e responde se é uma pessoa. Fica quem passa de 50% de "sim", limiar escolhido no desenvolvimento.`, // Experiments
  `Esta é a tabela do teste: seis ciclos, de três dias, de 1 a 125 pessoas, rodados uma vez, com tudo escolhido antes.
O YOLO ajustado erra por 2,5 pessoas em média; antes do ajuste, por 7,2.
O Qwen sozinho perde feio: 13,7 com o 27B e 31,7 com o 4B, que inventa dezenas de pessoas.
O melhor número é do YOLO + Qwen 4B, 2,2. Mas são duas pessoas de diferença em seis ciclos: chamamos isso de empate, não de vitória.
E olhando pessoa por pessoa, o Qwen não filtrou nenhum erro do YOLO: a pessoa a mais veio de baixar a confiança do YOLO, e o Qwen só aprovou.`, // Results
  `Antes de comparar detectores, o que mais pesa é contar cada pessoa uma vez.
Com as mesmas detecções do YOLO, somar as 12 vistas erra por 29,5 pessoas por ciclo, e por 44 a 66 nos ciclos cheios. Deduplicando pela homografia, o erro médio cai para 2,5.
Nenhuma troca de detector chega perto dessa diferença.
Passo para o Francisco, que mostra onde cada método ainda erra.`, // DedupEffect
  `Eu sou o Francisco. Mostro onde cada método erra, a reunião de 26/11, o que concluímos e como usar o código.`, // Part4
  `Aqui está o F1 por vista, que separa onde cada método erra.
Os métodos com YOLO ficam parecidos em todas as vistas. O ajuste resolveu os close-ups: G foi de 0,53 para 1,00.
O Qwen 27B sozinho cai justo nos close-ups, onde as pessoas são maiores: em G, responde que não há ninguém, mesmo vendo a vista inteira.
E o erro que todos os métodos com YOLO dividem é gente em pé: às 20h32, com 28 pessoas em pé, eles deixam de contar 20 a 22. Nenhum ciclo de desenvolvimento tinha gente em pé marcada, então o ajuste nunca viu esse caso.`, // Analysis
  `Por fim, outra reunião: 13 ciclos de 26/11, das 19h03 às 20h35. Rodamos o sistema sem mudar nada, e a curva conta a história do evento: a sala enche até umas 114 pessoas e esvazia em poucos minutos depois das 20h30.
E a linha laranja, o YOLO + Qwen 4B, quase coincide com a do YOLO: o Qwen aprovou 1513 de 1516 recortes. Ele não corrige o YOLO.`, // Meeting2611
  `Fechando em cinco pontos.
Um: a deduplicação entre vistas é o que mais pesa, de 29,5 para 2,5.
Dois: o YOLO ajustado é o melhor custo-benefício, sem treino nenhum.
Três: o multimodal sozinho perde para o YOLO, mesmo com 27 bilhões de parâmetros.
Quatro: YOLO + Qwen empata com o YOLO. O que sobra de erro no YOLO são pedaços de gente de verdade, e um "é uma pessoa?" aprova esses pedaços.
Cinco: o erro que sobra é gente em pé.`, // Conclusions
  `Os limites destes números.
Quase tudo vem de uma reunião, a de 22/10.
São 6 ciclos de teste, então 1 ou 2 pessoas de diferença entre métodos é ruído.
Cada ciclo teve um anotador só, e não medimos o erro humano.
O próximo passo já está capturado: os outros 12 ciclos de 26/11. Rotulados, eles ampliam o teste com a segunda reunião.`, // Limitations
  `Para usar: a captura grava as 12 vistas de um ciclo; o count_room conta com o YOLO; o verify roda o YOLO + Qwen, com o servidor no .env; a deduplicação vale para qualquer método; e o evaluate imprime a tabela contra o gabarito.
Tudo roda local, e só a deduplicação, o avaliador e a captura não precisam de nenhum pacote.`, // Usage
  `Usamos o Claude Code, com os modelos Opus e Sonnet, em código, documentação e no texto da entrega.
Desde 04/11, uma regra do repositório proíbe mostrar imagens de reunião ao assistente, e o gabarito foi rotulado à mão.
A explicação de cada arquivo está no relatório, e cada um de nós explica o código da própria parte.`, // GenAI
  `Obrigado! O código, o gabarito e as detecções estão no GitHub; as imagens não, por causa da LGPD.`, // Closing
];
