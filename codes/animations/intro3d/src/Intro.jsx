// 30 s intro: a room, a split-type aircon, one flat character and the sensor nodes.
// One narration line every 5 s. Everything is driven by the frame number.
import React, { useLayoutEffect, useMemo } from "react";
import { AbsoluteFill, Audio, Easing, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { useThree } from "@react-three/fiber";
import * as art from "./art";
import lines from "./lines.json";

export const FPS = 30;
const SLOT = 5 * FPS;
export const FRAMES = SLOT * lines.length;

const BLUE = "#5ab0ff";
const ORANGE = "#ffa23a";
const GREEN = "#5fd39a";
const PINK = "#ff8fb1";
const VIOLET = "#b49bff";

const ramp = (frame, from, to, a = 0, b = 1) =>
  interpolate(frame, [from, to], [a, b], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.inOut(Easing.cubic),
  });

// camera position and target at each moment (seconds)
const SHOTS = [
  [0, [2.6, 2.2, 6.6], [0.0, 1.55, 0]],
  [5, [1.2, 2.1, 5.4], [0.0, 1.65, 0]],
  [10, [-0.5, 2.0, 5.4], [-0.2, 1.6, 0]],
  [16, [0.5, 2.1, 5.3], [0.55, 1.75, 0]],
  [21, [0.9, 2.1, 6.0], [0.8, 1.5, 0]],
  [27, [1.7, 2.0, 5.9], [1.1, 1.5, 0.3]],
  [30, [1.75, 1.95, 5.7], [1.15, 1.48, 0.35]],
];

function CameraRig() {
  const frame = useCurrentFrame();
  const camera = useThree((state) => state.camera);
  useLayoutEffect(() => {
    const times = SHOTS.map((s) => s[0] * FPS);
    const at = (part, axis) =>
      interpolate(frame, times, SHOTS.map((s) => s[part][axis]), { easing: Easing.inOut(Easing.sin) });
    camera.position.set(at(1, 0), at(1, 1), at(1, 2));
    camera.lookAt(at(2, 0), at(2, 1), at(2, 2));
  }, [frame, camera]);
  return null;
}

const Box = ({ size, at, color, glow = 0, rotate }) => (
  <mesh position={at} rotation={rotate} castShadow receiveShadow>
    <boxGeometry args={size} />
    <meshStandardMaterial color={color} emissive={color} emissiveIntensity={glow} />
  </mesh>
);

const Room = () => (
  <>
    <Box size={[9, 0.1, 6]} at={[0, -0.05, 3]} color="#8a6f55" />
    <Box size={[9, 5, 0.1]} at={[0, 2.5, -0.05]} color="#d9d2c3" />
    <Box size={[0.1, 5, 6]} at={[-4.05, 2.5, 3]} color="#c3bcae" />
    {/* window */}
    <Box size={[0.04, 1.3, 1.8]} at={[-3.98, 1.9, 1.9]} color="#bfe3ff" glow={0.45} />
    <Box size={[0.06, 1.3, 0.06]} at={[-3.95, 1.9, 1.9]} color="#f4f1ea" />
    {/* rug */}
    <Box size={[2.6, 0.02, 1.8]} at={[-0.8, 0.01, 2]} color="#4f6d8f" />
    {/* table for the laptop */}
    <Box size={[1.3, 0.07, 0.8]} at={[2.2, 0.75, 1.4]} color="#6e5037" />
    {[-0.55, 0.55].map((x) =>
      [-0.3, 0.3].map((z) => <Box key={`${x}${z}`} size={[0.07, 0.72, 0.07]} at={[2.2 + x, 0.36, 1.4 + z]} color="#4a3626" />),
    )}
    {/* electrical panel */}
    <Box size={[0.5, 0.65, 0.1]} at={[2.75, 1.75, 0.05]} color="#8b93a1" />
    <Box size={[0.36, 0.48, 0.02]} at={[2.75, 1.75, 0.11]} color="#6d7583" />
  </>
);

const Aircon = () => (
  <group position={[0, 2.45, 0.2]}>
    <Box size={[1.8, 0.56, 0.38]} at={[0, 0, 0]} color="#f6f7f9" />
    <Box size={[1.66, 0.04, 0.3]} at={[0, 0.29, 0]} color="#c9ced6" />
    <Box size={[1.55, 0.1, 0.03]} at={[0, -0.17, 0.2]} color="#39414f" />
    <Box size={[1.5, 0.04, 0.2]} at={[0, -0.28, 0.24]} rotate={[0.5, 0, 0]} color="#e3e6eb" />
    <mesh position={[0.72, 0.08, 0.2]}>
      <sphereGeometry args={[0.025, 16, 16]} />
      <meshStandardMaterial color={GREEN} emissive={GREEN} emissiveIntensity={2} />
    </mesh>
  </group>
);

// streaks of cool air leaving the louver; `strength` 1 = normal
const Air = ({ strength }) => {
  const frame = useCurrentFrame();
  return Array.from({ length: 70 }, (_, i) => {
    const t = (frame * (0.009 + 0.007 * strength) + i * 0.618) % 1;
    const x = -0.68 + ((i * 7) % 70) / 70 * 1.36;
    const spread = 1 + 0.35 * t;
    return (
      <mesh key={i} position={[x * spread, 2.14 - 1.1 * t * t - 0.12 * t, 0.45 + 1.1 * t * (0.5 + 0.5 * strength)]} rotation={[0.9 - 0.6 * (1 - t), 0, 0]}>
        <boxGeometry args={[0.016, 0.016, 0.1 + 0.08 * strength]} />
        <meshBasicMaterial color="#3fa9ff" transparent opacity={(1 - t) * (0.25 + 0.65 * strength)} />
      </mesh>
    );
  });
};

const Tag = ({ text, color, at, height = 0.17, opacity = 1 }) => {
  const { map, aspect } = useMemo(() => art.label(text, color), [text, color]);
  return (
    <sprite position={at} scale={[height * aspect, height, 1]} renderOrder={10}>
      <spriteMaterial map={map} transparent opacity={opacity} depthTest={false} toneMapped={false} />
    </sprite>
  );
};

const Node = ({ at, color, start, children }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const grown = ramp(frame, start, start + 0.5 * fps);
  if (grown === 0) return null;
  const pulse = 0.55 + 0.35 * Math.sin((frame - start) / 6);
  return (
    <group position={at} scale={grown * (1 + 0.6 * (1 - ramp(frame, start + 10, start + 30)))}>
      {children}
      <mesh position={[0, 0, 0.06]}>
        <sphereGeometry args={[0.028, 16, 16]} />
        <meshStandardMaterial color={color} emissive={color} emissiveIntensity={pulse * 2} />
      </mesh>
    </group>
  );
};

// where the nodes sit (see the placement notes in the project)
const AMBIENT = [-1.55, 1.6, 0.06];
const AIRFLOW = [0.3, 1.9, 0.68];
const VIBRATION = [0.97, 2.45, 0.25];
const PANEL = [2.75, 1.75, 0.14];
const PROBES = [[-0.62, 2.79, 0.25], [-0.62, 2.47, 0.42], [-0.62, 2.23, 0.45]]; // inlet, coil, outlet
const RECEIVER = [1.75, 0.83, 1.45];
const SENSORS_FROM = 3 * SLOT;

const Sensors = () => {
  const frame = useCurrentFrame();
  const s = (seconds) => SENSORS_FROM + seconds * FPS;
  const tags = 1 - ramp(frame, 5 * SLOT - 10, 5 * SLOT + 10);
  const tag = (start) => ramp(frame, start + 6, start + 18) * tags;
  return (
    <>
      <Node at={AMBIENT} color={GREEN} start={s(0.3)}>
        <Box size={[0.2, 0.27, 0.08]} at={[0, 0, 0]} color="#2f7d5b" />
      </Node>
      {PROBES.map((p, i) => (
        <Node key={i} at={p} color={ORANGE} start={s(1.0 + 0.15 * i)}>
          <Box size={[0.13, 0.04, 0.04]} at={[0, 0, 0]} color="#c9771f" />
        </Node>
      ))}
      <Node at={VIBRATION} color={VIOLET} start={s(1.9)}>
        <Box size={[0.11, 0.17, 0.17]} at={[0, 0, 0]} color="#6c55c2" />
      </Node>
      <Node at={AIRFLOW} color={BLUE} start={s(2.7)}>
        <group rotation={[0, frame / 4, 0]}>
          {[0, 1, 2].map((i) => (
            <group key={i} rotation={[0, (i * 2 * Math.PI) / 3, 0]}>
              <Box size={[0.13, 0.012, 0.012]} at={[0.065, 0.05, 0]} color="#2c6fb0" />
              <Box size={[0.045, 0.05, 0.05]} at={[0.13, 0.05, 0]} color="#2c6fb0" />
            </group>
          ))}
        </group>
        <Box size={[0.03, 0.14, 0.03]} at={[0, -0.02, 0]} color="#2c6fb0" />
      </Node>
      <Node at={PANEL} color={PINK} start={s(3.5)}>
        <Box size={[0.14, 0.14, 0.05]} at={[0, 0, 0]} color="#b8496c" />
      </Node>
      {frame >= SENSORS_FROM && (
        <>
          <Tag text="room temperature and humidity" color={GREEN} at={[-1.55, 1.3, 0.2]} opacity={tag(s(0.3))} />
          <Tag text="3 temperature probes" color={ORANGE} at={[-1.55, 2.55, 0.5]} opacity={tag(s(1.0))} />
          <Tag text="vibration" color={VIOLET} at={[1.55, 2.45, 0.35]} opacity={tag(s(1.9))} />
          <Tag text="airflow" color={BLUE} at={[0.3, 1.63, 0.75]} opacity={tag(s(2.7))} />
          <Tag text="current (by Wi-Fi)" color={PINK} at={[2.75, 2.27, 0.2]} opacity={tag(s(3.5))} />
        </>
      )}
    </>
  );
};

// readings travelling: three nodes to the laptop's receiver, the current node out by Wi-Fi
const Packets = () => {
  const frame = useCurrentFrame();
  const from = 4 * SLOT;
  if (frame < from) return null;
  const routes = [
    [AMBIENT, RECEIVER, GREEN],
    [VIBRATION, RECEIVER, VIOLET],
    [AIRFLOW, RECEIVER, BLUE],
    [PANEL, [3.4, 3.2, 0.6], PINK],
  ];
  return routes.map(([a, b, color], r) =>
    [0, 1, 2, 3].map((k) => {
      const t = ((frame - from) / 45 + k / 4 + r * 0.07) % 1;
      if (frame - from < t * 45) return null;
      const lift = Math.sin(Math.PI * t) * 0.25;
      return (
        <mesh key={`${r}${k}`} position={[a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + lift, a[2] + (b[2] - a[2]) * t]}>
          <sphereGeometry args={[0.027, 12, 12]} />
          <meshBasicMaterial color={color} toneMapped={false} />
        </mesh>
      );
    }),
  );
};

const Laptop = () => {
  const frame = useCurrentFrame();
  const shown = Math.floor(ramp(frame, 4 * SLOT + 20, 5 * SLOT - 20, 0, 60));
  const odd = frame >= 5 * SLOT + 30;
  const map = useMemo(() => art.screen(shown, odd), [shown, odd]);
  return (
    <group position={[2.3, 0.8, 1.4]} rotation={[0, -0.12, 0]}>
      <Box size={[0.66, 0.03, 0.42]} at={[0, 0, 0.05]} color="#4a5160" />
      <group position={[0, 0.02, -0.16]} rotation={[-0.12, 0, 0]}>
        <Box size={[0.68, 0.44, 0.025]} at={[0, 0.22, 0]} color="#3a404d" />
        <mesh position={[0, 0.22, 0.015]}>
          <planeGeometry args={[0.63, 0.39]} />
          <meshBasicMaterial map={map} toneMapped={false} />
        </mesh>
      </group>
      {odd && <Tag text="check the unit" color={ORANGE} at={[0.05, 0.66, 0]} opacity={ramp(frame, 5 * SLOT + 30, 5 * SLOT + 45)} />}
    </group>
  );
};

const Character = () => {
  const frame = useCurrentFrame();
  const mood = frame < 2 * SLOT + 20 ? "calm" : frame < 3 * SLOT ? "warm" : frame < 5 * SLOT + 30 ? "curious" : "calm";
  const map = useMemo(() => art.character(mood), [mood]);
  const x = ramp(frame, 3 * SLOT - 10, 3 * SLOT + 30, -0.85, -2.0) + ramp(frame, 4 * SLOT, 4 * SLOT + 60, 0, 2.9);
  const z = ramp(frame, 3 * SLOT - 10, 3 * SLOT + 30, 0.85, 0.7) + ramp(frame, 4 * SLOT, 4 * SLOT + 60, 0, 0.7);
  const bob = 0.012 * Math.sin(frame / 9);
  return (
    <group position={[x, 0, z]} scale={0.82}>
      <mesh position={[0, 0.02, 0]} rotation={[-Math.PI / 2, 0, 0]} scale={[1, 0.45, 1]}>
        <circleGeometry args={[0.36, 32]} />
        <meshBasicMaterial color="#000000" transparent opacity={0.28} />
      </mesh>
      <mesh position={[0, 0.78 + bob, 0]}>
        <planeGeometry args={[1.07, 1.6]} />
        <meshBasicMaterial map={map} transparent alphaTest={0.05} toneMapped={false} />
      </mesh>
    </group>
  );
};

const Overlay = () => {
  const frame = useCurrentFrame();
  const line = Math.min(Math.floor(frame / SLOT), lines.length - 1);
  return (
    <AbsoluteFill style={{ fontFamily: "Segoe UI", color: "#eef2f8" }}>
      <div style={{ position: "absolute", top: 34, right: 40, fontSize: 30, padding: "6px 18px", background: "rgba(16,21,31,0.7)", borderRadius: 10 }}>
        Illustration, not real data
      </div>
      <div style={{ position: "absolute", bottom: 46, width: "100%", textAlign: "center" }}>
        <span style={{ fontSize: 48, padding: "12px 30px", background: "rgba(0,0,0,0.75)", borderRadius: 12 }}>{lines[line]}</span>
      </div>
    </AbsoluteFill>
  );
};

export const Intro = () => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  // the cooling weakens a little during the third line and stays weaker
  const strength = ramp(frame, 2 * SLOT, 2 * SLOT + 75, 1, 0.3);
  return (
    <AbsoluteFill style={{ backgroundColor: "#10151f" }}>
      <ThreeCanvas width={width} height={height} shadows camera={{ fov: 40, position: [2.6, 2.2, 6.6] }}>
        <CameraRig />
        <hemisphereLight args={["#ffffff", "#6b5a48", 1.5]} />
        <directionalLight position={[-2.5, 4, 4]} intensity={1.4} castShadow shadow-mapSize={[2048, 2048]} />
        <Room />
        <Aircon />
        <Air strength={strength} />
        <Sensors />
        <Packets />
        <Laptop />
        <Character />
      </ThreeCanvas>
      <Overlay />
      {lines.map((_, i) => (
        <Sequence key={i} from={i * SLOT} durationInFrames={SLOT}>
          <Audio src={staticFile(`line${i + 1}.mp3`)} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};
