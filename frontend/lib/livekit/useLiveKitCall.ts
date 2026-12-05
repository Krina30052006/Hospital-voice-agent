"use client";

import { useCallback, useRef, useState } from "react";
import type { CaptionLine } from "@/components/CaptionStream";

export type LiveKitStatus = "idle" | "connecting" | "connected" | "reconnecting" | "disconnected";

export function useLiveKitCall(
  dispatchEvent: (raw: unknown) => void,
  onCaption: (line: CaptionLine) => void,
) {
  const [status, setStatus] = useState<LiveKitStatus>("idle");
  const [error, setError] = useState<string | null>(null);
  const roomRef = useRef<any>(null);

  const connect = useCallback(async () => {
    setStatus("connecting");
    setError(null);
    const timeoutId = setTimeout(() => {
      setError("Connection is taking longer than expected...");
    }, 8000);

    try {
      const resp = await fetch("/api/livekit-token", { method: "POST" });
      if (!resp.ok) {
        throw new Error("Failed to fetch LiveKit token");
      }
      const { token, url } = await resp.json();
      const { Room, RoomEvent } = await import("livekit-client");
      const room = new Room();
      roomRef.current = room;

      room.on(RoomEvent.DataReceived, (payload: Uint8Array) => {
        try {
          const msg = JSON.parse(new TextDecoder().decode(payload));
          if (msg?.type === "transcript") {
            onCaption({
              id: `${Date.now()}-${Math.random()}`,
              speaker: msg.speaker === "user" || msg.speaker === "caller" ? "You" : "Agent",
              text: String(msg.text || ""),
              isFinal: Boolean(msg.is_final ?? true),
            });
          } else {
            dispatchEvent(msg);
          }
        } catch {
          // Ignore malformed data packets
        }
      });

      room.on(RoomEvent.TrackSubscribed, (track: any) => {
        if (track?.kind === "audio") {
          const el = track.attach();
          el.autoplay = true;
          document.body.appendChild(el);
        }
      });

      room.on(RoomEvent.Reconnecting, () => setStatus("reconnecting"));
      room.on(RoomEvent.Reconnected, () => setStatus("connected"));
      room.on(RoomEvent.Disconnected, () => setStatus("disconnected"));

      await room.connect(url, token);
      await room.startAudio().catch(() => {});
      await room.localParticipant.setMicrophoneEnabled(true);
      setStatus("connected");
    } catch (err: any) {
      setError(err?.message || "Could not connect to voice server.");
      setStatus("disconnected");
    } finally {
      clearTimeout(timeoutId);
    }
  }, [dispatchEvent, onCaption]);

  const disconnect = useCallback(async () => {
    if (roomRef.current) {
      await roomRef.current.disconnect();
      roomRef.current = null;
    }
    setStatus("disconnected");
  }, []);

  const sendAction = useCallback(async (payload: Record<string, unknown>) => {
    if (!roomRef.current) return;
    const data = new TextEncoder().encode(JSON.stringify(payload));
    await roomRef.current.localParticipant.publishData(data, { reliable: true });
  }, []);

  const setMuted = useCallback(async (muted: boolean) => {
    if (roomRef.current) {
      await roomRef.current.localParticipant.setMicrophoneEnabled(!muted);
    }
    await sendAction({ action: "mute", muted });
  }, [sendAction]);

  return { status, error, connect, disconnect, sendAction, setMuted };
}
