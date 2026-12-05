import { NextRequest, NextResponse } from "next/server";
import { jwtVerify } from "jose";

async function getSessionRole(req: NextRequest): Promise<"patient" | "admin" | null> {
  const token = req.cookies.get("session")?.value;
  if (!token) return null;
  const secret = process.env.JWT_SECRET || "dev-jwt-secret-change-in-prod";
  try {
    const { payload } = await jwtVerify(token, new TextEncoder().encode(secret));
    if (payload.role === "patient" || payload.role === "admin") {
      return payload.role;
    }
    return null;
  } catch {
    return null;
  }
}

export async function middleware(req: NextRequest) {
  const { pathname } = req.nextUrl;
  const role = await getSessionRole(req);

  if (pathname.startsWith("/dashboard")) {
    if (!role) {
      const url = new URL("/login", req.url);
      url.searchParams.set("next", pathname);
      return NextResponse.redirect(url);
    }
    if (role === "admin") {
      return NextResponse.redirect(new URL("/admin", req.url));
    }
  }

  if (pathname.startsWith("/admin") && pathname !== "/admin/login") {
    if (!role) {
      return NextResponse.redirect(new URL("/admin/login", req.url));
    }
    if (role === "patient") {
      return NextResponse.redirect(new URL("/dashboard", req.url));
    }
  }

  if ((pathname === "/login" || pathname === "/register") && role) {
    return NextResponse.redirect(new URL(role === "admin" ? "/admin" : "/dashboard", req.url));
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/dashboard/:path*", "/admin/:path*", "/login", "/register"],
};
