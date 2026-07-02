"use client";

type NebulaCoreProps = {
  size?: number;
  animated?: boolean;
  pulse?: boolean;
};

/** The single signature visual element of NEBULA — see docs/UI_GUIDELINES.md.
 * Used at three scales only: small+static (sidebar mark), large+breathing (landing hero),
 * and pulsing (active generation indicator in chat). Never used decoratively elsewhere. */
export function NebulaCore({ size = 40, animated = false, pulse = false }: NebulaCoreProps) {
  return (
    <div
      className={`relative rounded-full ${animated ? "animate-breathe" : ""} ${
        pulse ? "animate-pulse-core" : ""
      }`}
      style={{
        width: size,
        height: size,
        background:
          "conic-gradient(from 180deg, #8B6CFF, #4DD8E8, #FF6CD9, #8B6CFF)",
        filter: "blur(0.3px)",
      }}
      aria-hidden="true"
    >
      <div
        className="absolute inset-[15%] rounded-full"
        style={{
          background: "#0A0B10",
          filter: "blur(2px)",
          opacity: 0.55,
        }}
      />
    </div>
  );
}
