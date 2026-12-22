import { NextResponse } from "next/server";
import { spawn } from "node:child_process";
import path from "node:path";
import { sendMiniGayaNotification } from "@/lib/connectors/mini-gaya";

const SCRIPT = path.resolve(process.cwd(), "..", "mini_gaya", "harness_sync.py");

export async function POST(req: Request) {
  try {
    const body = await req.json().catch(() => ({}));
    const prompt = String(body.prompt || "").trim();
    const harness = String(body.harness || "antigravity").toLowerCase();
    const projectPath = String(body.projectPath || "");
    const sessionId = body.sessionId ? String(body.sessionId) : "";
    const title = body.title ? String(body.title) : "";
    const submit = body.submit !== false;
    const dryRun = Boolean(body.dryRun);

    if (!prompt) {
      return NextResponse.json({ ok: false, error: "Prompt cannot be empty" }, { status: 400 });
    }

    const payload = JSON.stringify({
      harness,
      prompt,
      projectPath,
      sessionId,
      title,
      submit,
      dryRun,
    });

    const args = [SCRIPT, "--dispatch"];
    if (dryRun) args.push("--dry-run");

    const result = await new Promise<any>((resolve, reject) => {
      const child = spawn("python", args, {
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
          reject(new Error(errOut.trim() || out.trim() || "Dispatch failed"));
        }
      });
      child.stdin.write(payload, "utf-8");
      child.stdin.end();
    });

    if (result?.ok && !dryRun) {
      // Best-effort live toast on Mini Gaya (ignore if offline)
      sendMiniGayaNotification(`Dispatched → ${harness.toUpperCase()} (${title || path.basename(projectPath) || "project"})`).catch(() => {});
    }

    return NextResponse.json(result, { status: result?.ok ? 200 : 500 });
  } catch (err: any) {
    return NextResponse.json(
      { ok: false, error: err?.message || "Dispatch error" },
      { status: 500 }
    );
  }
}
