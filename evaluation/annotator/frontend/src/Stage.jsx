// The image of one view with its points and ghosts, zoomable (wheel) and pannable (drag).
// Click on the image: new point. Click on a point: select. Drag a point: move. Alt+click: merge.
import { useEffect, useLayoutEffect, useRef, useState } from "react";

const DRAG_THRESHOLD_PX = 4; // less movement than this between press and release is a click
const POINT_RADIUS_PX = 8;   // on screen, whatever the zoom
const GHOST_RADIUS_PX = 12;
const MAX_ZOOM = 12;         // relative to fitting the whole image

export default function Stage({ imageUrl, imageSize, view, people, ghosts, selectedId, showGhosts,
                                onAdd, onSelect, onMove, onMerge, fitSignal }) {
  const containerRef = useRef(null);
  const transforms = useRef(new Map()); // view -> {scale, x, y}, so each view keeps its own zoom
  const [transform, setTransform] = useState({ scale: 1, x: 0, y: 0 });
  const [drag, setDrag] = useState(null);
  const [imageError, setImageError] = useState(false);
  const [width, height] = imageSize;

  const fitScale = () => {
    const box = containerRef.current.getBoundingClientRect();
    return Math.min(box.width / width, box.height / height);
  };

  const fit = () => {
    const box = containerRef.current.getBoundingClientRect();
    const scale = fitScale();
    return { scale, x: (box.width - width * scale) / 2, y: (box.height - height * scale) / 2 };
  };

  useLayoutEffect(() => {
    setTransform(transforms.current.get(view) ?? fit());
    setImageError(false);
  }, [view, imageUrl]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (fitSignal > 0) setTransform(fit());
  }, [fitSignal]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    transforms.current.set(view, transform);
  }, [view, transform]);

  // The wheel listener must be non-passive to stop the page from scrolling.
  useEffect(() => {
    const element = containerRef.current;
    const onWheel = (event) => {
      event.preventDefault();
      const box = element.getBoundingClientRect();
      const cursorX = event.clientX - box.left;
      const cursorY = event.clientY - box.top;
      setTransform((current) => {
        const minScale = fitScale() * 0.5;
        const factor = Math.exp(-event.deltaY * (event.ctrlKey ? 0.01 : 0.0015)); // ctrl = trackpad pinch
        const scale = Math.min(Math.max(current.scale * factor, minScale), fitScale() * MAX_ZOOM);
        const ratio = scale / current.scale;
        return { scale, x: cursorX - (cursorX - current.x) * ratio, y: cursorY - (cursorY - current.y) * ratio };
      });
    };
    element.addEventListener("wheel", onWheel, { passive: false });
    return () => element.removeEventListener("wheel", onWheel);
  }); // re-bound each render so fitScale sees the current size

  const toImage = (event) => {
    const box = containerRef.current.getBoundingClientRect();
    return [(event.clientX - box.left - transform.x) / transform.scale,
            (event.clientY - box.top - transform.y) / transform.scale];
  };

  const onPointerDown = (event) => {
    if (event.button !== 0) return;
    const target = event.target.closest("[data-kind]");
    containerRef.current.setPointerCapture(event.pointerId);
    setDrag({
      kind: target?.dataset.kind ?? "background",
      personId: target ? Number(target.dataset.person) : null,
      startX: event.clientX, startY: event.clientY,
      origin: transform, moved: false, position: null, altKey: event.altKey,
    });
  };

  const onPointerMove = (event) => {
    if (!drag) return;
    const dx = event.clientX - drag.startX;
    const dy = event.clientY - drag.startY;
    const moved = drag.moved || Math.hypot(dx, dy) > DRAG_THRESHOLD_PX;
    if (!moved) return;
    if (drag.kind === "point") {
      setDrag({ ...drag, moved, position: clampToImage(toImage(event)) });
    } else {
      setDrag({ ...drag, moved });
      setTransform({ ...drag.origin, x: drag.origin.x + dx, y: drag.origin.y + dy });
    }
  };

  const onPointerUp = (event) => {
    if (!drag) return;
    const { kind, personId, moved, altKey } = drag;
    setDrag(null);
    if (kind === "point") {
      if (moved) onMove(personId, clampToImage(toImage(event)));
      else if (altKey) onMerge(personId);
      else onSelect(personId);
    } else if (!moved) {
      const position = toImage(event);
      if (insideImage(position)) onAdd(position, kind === "ghost" ? personId : null); // ignore the margin
    }
  };

  const insideImage = ([x, y]) => x >= 0 && x < width && y >= 0 && y < height;
  const clampToImage = ([x, y]) => [Math.min(Math.max(x, 0), width - 0.1), Math.min(Math.max(y, 0), height - 0.1)];

  const r = POINT_RADIUS_PX / transform.scale;
  const gr = GHOST_RADIUS_PX / transform.scale;
  const visibleGhosts = showGhosts ? ghosts : ghosts.filter((g) => g.personId === selectedId);

  return (
    <div
      ref={containerRef}
      className={`stage${drag?.moved && drag.kind !== "point" ? " panning" : ""}`}
      onPointerDown={onPointerDown}
      onPointerMove={onPointerMove}
      onPointerUp={onPointerUp}
      onPointerCancel={() => setDrag(null)}
    >
      <div
        className="canvas"
        style={{ width, height, transform: `translate(${transform.x}px, ${transform.y}px) scale(${transform.scale})` }}
      >
        {imageError ? (
          <div className="image-missing" style={{ width, height }}>Imagem não encontrada: {view}.jpg</div>
        ) : (
          <img src={imageUrl} width={width} height={height} alt={view} draggable={false}
               onError={() => setImageError(true)} />
        )}
        <svg viewBox={`0 0 ${width} ${height}`} width={width} height={height}>
          {visibleGhosts.map(({ personId, position: [x, y] }) => (
            <g key={`g${personId}`} data-kind="ghost" data-person={personId}
               className={`ghost${personId === selectedId ? " selected" : ""}`}>
              <circle cx={x} cy={y} r={gr} />
              {personId === selectedId && (
                <path d={`M${x - 2.2 * gr} ${y}H${x - 1.3 * gr}M${x + 1.3 * gr} ${y}H${x + 2.2 * gr}`
                         + `M${x} ${y - 2.2 * gr}V${y - 1.3 * gr}M${x} ${y + 1.3 * gr}V${y + 2.2 * gr}`} />
              )}
            </g>
          ))}
          {people.filter((p) => p.points[view]).map((person) => {
            const dragging = drag?.kind === "point" && drag.personId === person.id && drag.position;
            const [x, y] = dragging ? drag.position : [person.points[view].x, person.points[view].y];
            const classes = ["point", person.id === selectedId && "selected", person.standing && "standing",
                             person.uncertain && "uncertain"].filter(Boolean).join(" ");
            return (
              <g key={person.id} data-kind="point" data-person={person.id} className={classes}>
                <circle cx={x} cy={y} r={person.id === selectedId ? r * 1.4 : r} />
                {person.id === selectedId && (
                  <text x={x + 2 * r} y={y - 1.5 * r} style={{ fontSize: 13 / transform.scale }}>{person.id}</text>
                )}
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
}
