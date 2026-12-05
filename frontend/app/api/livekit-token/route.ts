import crypto from "crypto";
import { NextResponse } from "next/server";

function base64Url(input: Buffer | string): string {
  return Buffer.from(input)
    .toString("base64")
    .replace(/=/g, "")
    .replace(/\+/g, "-")
    .replace(/\//g, "_");
}

function signLiveKitJwt(
  apiKey: string,
  apiSecret: string,
  roomName: string,
  identity: string,
): string {
  const now = Math.floor(Date.now() / 1000);
  const header = base64Url(JSON.stringify({ alg: "HS256", typ: "JWT" }));
  const payload = base64Url(
    JSON.stringify({
      iss: apiKey,
      sub: identity,
      nbf: now,
      exp: now + 3600,
      video: {
        room: roomName,
        roomJoin: true,
        canPublish: true,
        canSubscribe: true,
        canPublishData: true,
      },
    }),
  );
  const sig = base64Url(
    crypto.createHmac("sha256", apiSecret).update(`${header}.${payload}`).digest(),
  );
  return `${header}.${payload}.${sig}`;
}

export async function POST(req: Request) {
  const apiKey = process.env.LIVEKIT_API_KEY;
  const apiSecret = process.env.LIVEKIT_API_SECRET;
  const url = process.env.LIVEKIT_URL || "wss://localhost:7880";

  if (!apiKey || !apiSecret) {
    return NextResponse.json(
      { error: "LiveKit credentials are not configured on the server." },
      { status: 500 },
    );
  }

  const body = await req.json().catch(() => ({}));
  const roomName = typeof body?.roomName === "string" && body.roomName ? body.roomName : `call-${crypto.randomUUID().slice(0, 8)}`;
  const identity = `caller-${crypto.randomUUID().slice(0, 8)}`;
  const token = signLiveKitJwt(apiKey, apiSecret, roomName, identity);

  return NextResponse.json({ token, url, roomName });
}
