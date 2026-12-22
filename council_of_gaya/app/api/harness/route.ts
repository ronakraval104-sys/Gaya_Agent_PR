import { NextResponse } from "next/server";
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import path from "node:path";

const execFileAsync = promisify(execFile);
const SCRIPT = path.resolve(process.cwd(), "..", "mini_gaya", "harness_sync.py");

export const dynamic = "force-dynamic";

export async function GET() {
  try {
    const { stdout } = await execFileAsync("python", [SCRIPT, "--summary"], {
      timeout: 12_000,
      maxBuffer: 4 * 1024 * 1024,
      windowsHide: true,
    });
    const data = JSON.parse(stdout);
    return NextResponse.json({ ok: true, ...data });
  } catch (err: any) {
    return NextResponse.json(
      { ok: false, error: err?.message || "Failed to read harness state" },
      { status: 500 }
    );
  }
}
