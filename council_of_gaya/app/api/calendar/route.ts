import { NextResponse } from "next/server";
import { execFile, spawn } from "node:child_process";
import { promisify } from "node:util";
import path from "node:path";

const execFileAsync = promisify(execFile);
const SCRIPT = path.resolve(process.cwd(), "..", "mini_gaya", "calendar_sync.py");

export const dynamic = "force-dynamic";

export async function GET() {
  try {
    const { stdout } = await execFileAsync("python", [SCRIPT, "--status"], {
      timeout: 12_000,
      maxBuffer: 4 * 1024 * 1024,
      windowsHide: true,
    });
    return NextResponse.json({ ok: true, ...JSON.parse(stdout) });
  } catch (err: any) {
    return NextResponse.json(
      { ok: false, error: err?.message || "Failed to read calendar mirror" },
      { status: 500 }
    );
  }
}

export async function POST(req: Request) {
  try {
    const body = await req.json().catch(() => ({}));
    const action = String(body.action || "backfill");

    if (action === "backfill") {
      const days = Math.max(1, Math.min(30, Number(body.days) || 10));
      const { stdout } = await execFileAsync("python", [SCRIPT, "--backfill", String(days)], {
        timeout: 15_000,
        windowsHide: true,
      });
      return NextResponse.json(JSON.parse(stdout));
    }

    if (action === "add") {
      const title = String(body.title || "").trim();
      if (!title) {
        return NextResponse.json({ ok: false, error: "Title is required" }, { status: 400 });
      }
      const payload = JSON.stringify({
        title,
        start: body.start || new Date().toISOString(),
        end: body.end || undefined,
        project: body.project || "",
        harness: body.harness || "antigravity",
        notes: body.notes || "",
        status: body.status || "scheduled",
      });
      const result = await new Promise<any>((resolve, reject) => {
        const child = spawn("python", [SCRIPT, "--add"], {
          windowsHide: true,
          stdio: ["pipe", "pipe", "pipe"],
        });
        let out = "";
        let errOut = "";
        child.stdout.on("data", (d) => (out += d.toString()));
        child.stderr.on("data", (d) => (errOut += d.toString()));
        child.on("error", reject);
        child.on("close", () => {
          try {
            resolve(JSON.parse(out.trim()));
          } catch {
            reject(new Error(errOut.trim() || out.trim() || "Calendar add failed"));
          }
        });
        child.stdin.write(payload, "utf-8");
        child.stdin.end();
      });
      return NextResponse.json(result, { status: result?.ok ? 200 : 500 });
    }

    return NextResponse.json({ ok: false, error: `Unknown action: ${action}` }, { status: 400 });
  } catch (err: any) {
    return NextResponse.json(
      { ok: false, error: err?.message || "Calendar action failed" },
      { status: 500 }
    );
  }
}
