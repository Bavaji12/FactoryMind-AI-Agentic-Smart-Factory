import { Canvas, useThree } from "@react-three/fiber";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { CanvasTexture } from "three";
import { useEffect, useMemo } from "react";
import type { Machine } from "../types";

function MachineLabel({ machine, color }: { machine: Machine; color: string }) {
  const texture = useMemo(() => {
    const canvas = document.createElement("canvas");
    canvas.width = 512;
    canvas.height = 96;
    const context = canvas.getContext("2d");
    if (!context) throw new Error("Unable to create the digital-twin label canvas.");
    context.fillStyle = "#101612";
    context.fillRect(0, 0, canvas.width, canvas.height);
    context.fillStyle = color;
    context.beginPath();
    context.arc(22, 29, 8, 0, Math.PI * 2);
    context.fill();
    context.fillStyle = "#dce7de";
    context.font = "bold 28px monospace";
    context.fillText(machine.id, 42, 38);
    context.fillStyle = "#8e9b91";
    context.font = "20px monospace";
    context.fillText(`${machine.health_score}% HEALTH`, 42, 70);
    return new CanvasTexture(canvas);
  }, [color, machine.health_score, machine.id]);

  useEffect(() => () => texture.dispose(), [texture]);
  return <sprite position={[0, 1.24, 0]} scale={[1.6, 0.3, 1]}><spriteMaterial map={texture} transparent depthWrite={false} /></sprite>;
}

function CameraControls() {
  const { camera, gl } = useThree();
  useEffect(() => {
    const controls = new OrbitControls(camera, gl.domElement);
    controls.enablePan = false;
    controls.minDistance = 6;
    controls.maxDistance = 14;
    controls.maxPolarAngle = Math.PI / 2.1;
    controls.target.set(0, 0.2, 0);
    controls.update();
    return () => controls.dispose();
  }, [camera, gl]);
  return null;
}

function MachineNode({ machine, position, onSelect }: { machine: Machine; position: [number, number, number]; onSelect: () => void }) {
  const color = machine.health_score < 45 ? "#ff6666" : machine.health_score < 75 ? "#ffc56d" : "#80ed91";
  return (
    <group position={position} onClick={(event) => { event.stopPropagation(); onSelect(); }}>
      <mesh position={[0, 0.42, 0]} castShadow>
        <boxGeometry args={[1.15, 0.82, 0.9]} />
        <meshStandardMaterial color="#1c2921" metalness={0.65} roughness={0.35} />
      </mesh>
      <mesh position={[0, 0.44, 0.47]}>
        <boxGeometry args={[0.5, 0.3, 0.035]} />
        <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.4} />
      </mesh>
      <mesh position={[0, 0.92, 0]}>
        <sphereGeometry args={[0.085, 16, 16]} />
        <meshStandardMaterial color={color} emissive={color} emissiveIntensity={1.4} />
      </mesh>
      <mesh position={[0, 0.04, 0]} receiveShadow>
        <boxGeometry args={[1.42, 0.09, 1.15]} />
        <meshStandardMaterial color="#26312a" metalness={0.4} roughness={0.62} />
      </mesh>
      <mesh position={[0, 0.02, 0]}>
        <boxGeometry args={[1.7, 0.05, 1.38]} />
        <meshStandardMaterial color="#121916" />
      </mesh>
      <MachineLabel machine={machine} color={color} />
    </group>
  );
}

export default function FactoryScene({ machines, onSelect }: { machines: Machine[]; onSelect: (id: string) => void }) {
  const positions: [number, number, number][] = [[-4, 0, 0], [-2, 0, 0], [0, 0, 0], [2, 0, 0], [4, 0, 0]];
  return (
    <Canvas camera={{ position: [0, 5.5, 9.5], fov: 40 }} shadows>
      <color attach="background" args={["#0c110e"]} />
      <ambientLight intensity={1.25} />
      <directionalLight position={[4, 7, 5]} intensity={2.2} castShadow />
      <gridHelper args={[14, 28, "#2c4934", "#1a2920"]} position={[0, -0.04, 0]} />
      <mesh position={[0, -0.12, 0]}>
        <boxGeometry args={[12, 0.12, 2.5]} />
        <meshStandardMaterial color="#141b17" metalness={0.2} roughness={0.7} />
      </mesh>
      {machines.map((machine, index) => (
        <MachineNode key={machine.id} machine={machine} position={positions[index] ?? [0, 0, 0]} onSelect={() => onSelect(machine.id)} />
      ))}
      <CameraControls />
    </Canvas>
  );
}
