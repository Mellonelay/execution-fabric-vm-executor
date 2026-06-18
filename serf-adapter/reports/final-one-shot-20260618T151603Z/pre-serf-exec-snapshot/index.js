/*
  Mellonelay Execution Fabric
  Platform Engines V3 wrapper.

  runtime-core.js preserves V3.1B.
  platform-v1-wrapper.js preserves V1E.
  engine-v2.js preserves V2F.
  platform-v2-wrapper.js preserves V2F index.
  engine-v3.js handles final V3 routes first.

  Required marker retained for build guard:
  phase3r_noop_registry
*/

import engineV3 from "./engine-v3.js";
import platformV2 from "./platform-v2-wrapper.js";

export { AgentOrchestrator } from "./runtime-core.js";

function json(payload, status = 200) {
  return new Response(JSON.stringify(payload), {
    status,
    headers: {
      "content-type": "application/json; charset=utf-8"
    }
  });
}


/* ===== EF_GPT_SAFE_OPENAPI_TOP_WRAPPER_START ===== */

function efGptCoreSchemaObject(description = "Flexible object.") {
  return {
    type: "object",
    description,
    properties: {},
    additionalProperties: true
  };
}

function efGptCoreRequestSchema() {
  return {
    type: "object",
    description: "Execution Fabric request body. Use only fields relevant to the selected operation.",
    properties: {
      agent_id: { type: "string", description: "Existing agent identifier." },
      topic: { type: "string", description: "Research or execution topic." },
      urls: { type: "array", description: "URL list.", items: { type: "string" } },
      targets: { type: "array", description: "Target URL or document list.", items: { type: "string" } },

      steps: {
        type: "array",
        description: "Workflow steps.",
        items: {
          type: "object",
          description: "Workflow step.",
          properties: {
            tool: { type: "string", description: "Tool name." },
            input: {
              type: "object",
              description: "Tool input object.",
              properties: {},
              additionalProperties: true
            }
          },
          additionalProperties: true
        }
      },

      node_id: { type: "string", description: "Graph node id." },
      node_key: { type: "string", description: "Graph node key." },
      node_type: { type: "string", description: "Graph node type." },
      label: { type: "string", description: "Graph node label." },
      source_node_id: { type: "string", description: "Source graph node id." },
      target_node_id: { type: "string", description: "Target graph node id." },
      edge_type: { type: "string", description: "Graph edge type." },
      start_node_id: { type: "string", description: "Starting graph node id." },
      graph_id: { type: "string", description: "Graph id." },
      project_id: { type: "string", description: "Project id." },
      depth: { type: "integer", description: "Traversal depth." },
      hops: { type: "integer", description: "Traversal hops." },
      iterations: { type: "integer", description: "Algorithm iteration count." },
      damping: { type: "number", description: "PageRank damping factor." },

      nodes: {
        type: "array",
        description: "Graph nodes to import.",
        items: {
          type: "object",
          description: "Graph import node.",
          properties: {
            id: { type: "string" },
            node_key: { type: "string" },
            node_type: { type: "string" },
            label: { type: "string" },
            confidence: { type: "string" },
            metadata: {
              type: "object",
              description: "Node metadata.",
              properties: {},
              additionalProperties: true
            }
          },
          additionalProperties: true
        }
      },

      edges: {
        type: "array",
        description: "Graph edges to import.",
        items: {
          type: "object",
          description: "Graph import edge.",
          properties: {
            id: { type: "string" },
            source: { type: "string" },
            target: { type: "string" },
            source_node_id: { type: "string" },
            target_node_id: { type: "string" },
            edge_type: { type: "string" },
            confidence: { type: "string" },
            weight: { type: "number" },
            metadata: {
              type: "object",
              description: "Edge metadata.",
              properties: {},
              additionalProperties: true
            }
          },
          additionalProperties: true
        }
      },

      repo_url: { type: "string", description: "Repository URL." },
      url: { type: "string", description: "Generic URL." },
      branch: { type: "string", description: "Repository branch." },
      state: { type: "string", description: "Issue or PR state." },
      max_files: { type: "integer", description: "Maximum files to inspect." },

      skill_id: { type: "string", description: "Skill package id." },
      slug: { type: "string", description: "Skill slug." },
      name: { type: "string", description: "Name." },
      version: { type: "string", description: "Version string." },
      description: { type: "string", description: "Description text." },
      actions: { type: "array", description: "Action names.", items: { type: "string" } },
      inputs: {
        type: "object",
        description: "Declared input schema or input metadata.",
        properties: {},
        additionalProperties: true
      },
      outputs: {
        type: "object",
        description: "Declared output schema or output metadata.",
        properties: {},
        additionalProperties: true
      },
      guardrails: { type: "array", description: "Guardrail names.", items: { type: "string" } },

      artifact_key: { type: "string", description: "R2 artifact key." },
      key: { type: "string", description: "Generic key." },
      title: { type: "string", description: "Title." },
      audit_type: { type: "string", description: "Audit type." },
      limit: { type: "integer", description: "Maximum rows/items to return." },
      max_bytes: { type: "integer", description: "Maximum bytes to return." },
      metadata: {
        type: "object",
        description: "General metadata.",
        properties: {},
        additionalProperties: true
      }
    },
    additionalProperties: true
  };
}

function efAgentCreateRequestSchema() {
  return {
    type: "object",
    description: "Agent creation request body.",
    properties: {
      agent_id: { type: "string", description: "Existing agent identifier." },
      topic: { type: "string", description: "Research or execution topic." },
      urls: { type: "array", description: "URL list.", items: { type: "string" } },
      targets: { type: "array", description: "Target URL or document list.", items: { type: "string" } },
      metadata: {
        type: "object",
        description: "General metadata.",
        properties: {},
        additionalProperties: true
      }
    },
    additionalProperties: false
  };
}

function efGptCorePost(operationId) {
  const schema = operationId === "createAgent"
    ? efAgentCreateRequestSchema()
    : efGptCoreRequestSchema();
  return {
    post: {
      operationId,
      responses: efGptCoreResponses(),
      requestBody: {
        required: false,
        content: {
          "application/json": {
            schema
          }
        }
      }
    }
  };
}

function efGptCoreGet(operationId) {
  return {
    get: {
      operationId,
      responses: efGptCoreResponses()
    }
  };
}

function efGptCoreResponses() {
  return {
    "200": { description: "Success" },
    "400": { description: "Bad request" },
    "401": { description: "Unauthorized" },
    "404": { description: "Not found" },
    "409": { description: "State conflict" },
    "500": { description: "Runtime error" }
  };
}

function efGptCoreOpenApi30() {
  return {
    openapi: "3.1.0",
    info: {
      title: "Mellonelay Execution Fabric GPT Core",
      version: "3.0.2-gpt-core-top-wrapper",
      description: "GPT Builder compatible core schema with exactly 30 operations and property-defined request schemas."
    },
    servers: [{ url: "https://worker.mloneslot99.com" }],
    components: {
      schemas: {},
      securitySchemes: {
        bearerAuth: {
          type: "http",
          scheme: "bearer"
        }
      }
    },
    security: [{ bearerAuth: [] }],
    paths: {
      "/health": efGptCoreGet("healthCheck"),
      "/agent/create": efGptCorePost("createAgent"),
      "/research/run": efGptCorePost("runResearch"),
      "/research/list": efGptCoreGet("listResearch"),
      "/workflow/run": efGptCorePost("runWorkflow"),
      "/workflow/list": efGptCoreGet("listWorkflows"),

      "/graph/status": efGptCoreGet("graphStatus"),
      "/graph/node/upsert": efGptCorePost("graphNodeUpsertV2"),
      "/graph/edge/upsert": efGptCorePost("graphEdgeUpsertV2"),
      "/graph/import": efGptCorePost("graphImportV2"),
      "/graph/export": efGptCorePost("graphExportV2"),
      "/graph/k-hop": efGptCorePost("graphKHopV3"),
      "/graph/degree-summary": efGptCorePost("graphDegreeSummaryV3"),
      "/graph/pagerank-lite": efGptCorePost("graphPageRankLiteV3"),
      "/graph/impact-report": efGptCorePost("graphImpactReportV3"),

      "/repo/crawl-v2": efGptCorePost("repoCrawlV2"),
      "/repo/file-index": efGptCorePost("repoFileIndexV2"),
      "/repo/issues-v3": efGptCorePost("repoIssuesV3"),
      "/repo/releases-v3": efGptCorePost("repoReleasesV3"),
      "/repo/prs-v3": efGptCorePost("repoPRsV3"),
      "/repo/dependency-scan-v3": efGptCorePost("repoDependencyScanV3"),

      "/skill/forge-v2": efGptCorePost("skillForgeV2"),
      "/skill/artifacts": efGptCorePost("skillArtifactsV2"),
      "/skill/validate-v3": efGptCorePost("skillValidateV3"),
      "/skill/export-bundle-v3": efGptCorePost("skillExportBundleV3"),
      "/skill/install-plan-v3": efGptCorePost("skillInstallPlanV3"),

      "/ops/artifacts": efGptCorePost("opsArtifactsV2"),
      "/ops/audit": efGptCorePost("opsAuditV2"),
      "/ops/artifact-get-v3": efGptCorePost("opsArtifactGetV3"),
      "/ops/final-status-v3": efGptCoreGet("opsFinalStatusV3")
    }
  };
}

/* ===== EF_GPT_SAFE_OPENAPI_TOP_WRAPPER_END ===== */



/* ===== EF_VM_EXEC_BRIDGE_R1R2_START ===== */

function efVmJson(payload, status = 200) {
  return new Response(JSON.stringify(payload), {
    status,
    headers: {
      "content-type": "application/json; charset=utf-8",
      "cache-control": "no-store"
    }
  });
}

function efVmUnauthorized() {
  return efVmJson({ ok: false, error: "unauthorized" }, 401);
}

function efVmAuthorized(request, env) {
  const expected = env.EXECUTION_FABRIC_TOKEN || "";
  const got = request.headers.get("Authorization") || "";
  return expected.length > 0 && got === `Bearer ${expected}`;
}

function efVmAllowedCommand(command) {
  return new Set(["status", "dry_run", "list_reports", "runtime_tree", "ef_final_status", "ipbl_source_audit", "shell_exec"]).has(command);
}

async function efVmReadBody(request) {
  try {
    return await request.json();
  } catch {
    return {};
  }
}

async function efVmHandleJobRequest(request, env) {
  if (!efVmAuthorized(request, env)) {
    return efVmUnauthorized();
  }

  if (!env.RUNTIME_DB) {
    return efVmJson({ ok: false, error: "missing RUNTIME_DB binding" }, 500);
  }

  const url = new URL(request.url);
  const path = url.pathname;

    // EF_FETCH_AND_STORE_V1_ROUTE
    if (path === "/fetch-and-store") {
      return efHandleFetchAndStore(request, env);
    }

  const now = new Date().toISOString();

  if (path === "/vm/jobs/create" && request.method === "POST") {
    const body = await efVmReadBody(request);
    const command = String(body.command || "").trim();

    if (!efVmAllowedCommand(command)) {
      return efVmJson({
        ok: false,
        error: "command_not_allowed",
        allowed_commands: ["status", "dry_run", "list_reports", "runtime_tree", "ef_final_status", "ipbl_source_audit", "shell_exec"]
      }, 400);
    }

    const id = crypto.randomUUID();
    const payload = {
      command,
      args: body.args || {},
      note: body.note || "",
      timeout_ms: Math.min(Math.max(Number(body.timeout_ms || 30000), 1000), 600000),
      created_by: "execution_fabric_action"
    };

    await env.RUNTIME_DB.prepare(`
      INSERT INTO vm_exec_jobs
      (id, command, status, payload_json, created_at, updated_at)
      VALUES (?, ?, 'pending', ?, ?, ?)
    `).bind(id, command, JSON.stringify(payload), now, now).run();

    return efVmJson({
      ok: true,
      engine: "vm-job-create-r1r2",
      job_id: id,
      command,
      status: "pending",
      time: now
    });
  }

  if (path === "/vm/jobs/list" && (request.method === "POST" || request.method === "GET")) {
    const body = request.method === "POST" ? await efVmReadBody(request) : {};
    const limit = Math.min(Math.max(Number(body.limit || url.searchParams.get("limit") || 20), 1), 50);

    const rows = await env.RUNTIME_DB.prepare(`
      SELECT id, command, status, worker_id, created_at, claimed_at, completed_at, updated_at, error
      FROM vm_exec_jobs
      ORDER BY created_at DESC
      LIMIT ?
    `).bind(limit).all();

    return efVmJson({
      ok: true,
      engine: "vm-job-list-r1r2",
      jobs: rows.results || [],
      count: (rows.results || []).length,
      time: now
    });
  }

  if (path === "/vm/jobs/get" && (request.method === "POST" || request.method === "GET")) {
    const body = request.method === "POST" ? await efVmReadBody(request) : {};
    const jobId = String(body.job_id || body.id || url.searchParams.get("job_id") || url.searchParams.get("id") || "");

    if (!jobId) {
      return efVmJson({ ok: false, error: "missing_job_id" }, 400);
    }

    const row = await env.RUNTIME_DB.prepare(`
      SELECT *
      FROM vm_exec_jobs
      WHERE id = ?
    `).bind(jobId).first();

    if (!row) {
      return efVmJson({ ok: false, error: "job_not_found", job_id: jobId }, 404);
    }

    return efVmJson({
      ok: true,
      engine: "vm-job-get-r1r2",
      job: row,
      time: now
    });
  }

  if (path === "/vm/jobs/cancel" && request.method === "POST") {
    const body = await efVmReadBody(request);
    const jobId = String(body.job_id || body.id || "");
    const reason = String(body.reason || "operator_cancelled").slice(0, 500);
    const staleAfterSeconds = Math.min(Math.max(Number(body.stale_after_seconds || 900), 60), 86400);
    const force = body.force === true;

    if (!jobId) {
      return efVmJson({ ok: false, error: "missing_job_id" }, 400);
    }

    const row = await env.RUNTIME_DB.prepare(`
      SELECT * FROM vm_exec_jobs WHERE id = ?
    `).bind(jobId).first();

    if (!row) {
      return efVmJson({ ok: false, error: "job_not_found", job_id: jobId }, 404);
    }

    if (["completed", "failed"].includes(row.status)) {
      return efVmJson({ ok: true, engine: "vm-job-cancel-v1", changed: false, job: row, time: now });
    }

    if (row.status === "running" && !force) {
      const claimedMs = Date.parse(row.claimed_at || row.updated_at || row.created_at || "");
      const ageSeconds = Number.isFinite(claimedMs) ? Math.floor((Date.now() - claimedMs) / 1000) : 0;
      if (ageSeconds < staleAfterSeconds) {
        return efVmJson({
          ok: false,
          error: "running_job_not_stale",
          job_id: jobId,
          age_seconds: ageSeconds,
          stale_after_seconds: staleAfterSeconds
        }, 409);
      }
    }

    const error = `cancelled:${reason}`;
    await env.RUNTIME_DB.prepare(`
      UPDATE vm_exec_jobs
      SET status = 'failed', error = ?, completed_at = ?, updated_at = ?
      WHERE id = ? AND status IN ('pending', 'running')
    `).bind(error, now, now, jobId).run();

    const updated = await env.RUNTIME_DB.prepare(`
      SELECT * FROM vm_exec_jobs WHERE id = ?
    `).bind(jobId).first();

    return efVmJson({ ok: true, engine: "vm-job-cancel-v1", changed: true, job: updated, time: now });
  }

  if (path === "/vm/jobs/recover" && request.method === "POST") {
    const body = await efVmReadBody(request);
    const jobId = String(body.job_id || body.id || "");
    const staleAfterSeconds = Math.min(Math.max(Number(body.stale_after_seconds || 900), 60), 86400);
    const cutoff = new Date(Date.now() - staleAfterSeconds * 1000).toISOString();

    let rows;
    if (jobId) {
      const row = await env.RUNTIME_DB.prepare(`
        SELECT * FROM vm_exec_jobs
        WHERE id = ? AND status = 'running'
          AND COALESCE(claimed_at, updated_at, created_at) <= ?
      `).bind(jobId, cutoff).first();
      rows = row ? [row] : [];
    } else {
      const found = await env.RUNTIME_DB.prepare(`
        SELECT * FROM vm_exec_jobs
        WHERE status = 'running'
          AND COALESCE(claimed_at, updated_at, created_at) <= ?
        ORDER BY claimed_at ASC
        LIMIT 50
      `).bind(cutoff).all();
      rows = found.results || [];
    }

    const recovered = [];
    for (const row of rows) {
      const error = `stale_recovered: exceeded ${staleAfterSeconds}s without completion`;
      await env.RUNTIME_DB.prepare(`
        UPDATE vm_exec_jobs
        SET status = 'failed', error = ?, completed_at = ?, updated_at = ?
        WHERE id = ? AND status = 'running'
      `).bind(error, now, now, row.id).run();
      recovered.push(row.id);
    }

    return efVmJson({
      ok: true,
      engine: "vm-job-recover-v1",
      stale_after_seconds: staleAfterSeconds,
      cutoff,
      recovered_job_ids: recovered,
      recovered_count: recovered.length,
      time: now
    });
  }

  if (path === "/vm/executor/status" && (request.method === "POST" || request.method === "GET")) {
    const counts = await env.RUNTIME_DB.prepare(`
      SELECT status, COUNT(*) AS count
      FROM vm_exec_jobs
      GROUP BY status
    `).all();
    const latest = await env.RUNTIME_DB.prepare(`
      SELECT id, command, status, worker_id, created_at, claimed_at, completed_at, updated_at, error
      FROM vm_exec_jobs
      ORDER BY COALESCE(updated_at, created_at) DESC
      LIMIT 10
    `).all();
    return efVmJson({
      ok: true,
      engine: "vm-executor-ledger-status-v1",
      status_counts: counts.results || [],
      latest_jobs: latest.results || [],
      note: "Ledger status only; this route does not assert systemd process health.",
      time: now
    });
  }

  if (path === "/vm/jobs/claim" && request.method === "POST") {
    const body = await efVmReadBody(request);
    const workerId = String(body.worker_id || "vm-executor-default").slice(0, 160);

    const row = await env.RUNTIME_DB.prepare(`
      SELECT *
      FROM vm_exec_jobs
      WHERE status = 'pending'
      ORDER BY created_at ASC
      LIMIT 1
    `).first();

    if (!row) {
      return efVmJson({
        ok: true,
        engine: "vm-job-claim-r1r2",
        job: null,
        time: now
      });
    }

    await env.RUNTIME_DB.prepare(`
      UPDATE vm_exec_jobs
      SET status = 'running',
          worker_id = ?,
          claimed_at = ?,
          updated_at = ?
      WHERE id = ? AND status = 'pending'
    `).bind(workerId, now, now, row.id).run();

    const claimed = await env.RUNTIME_DB.prepare(`
      SELECT *
      FROM vm_exec_jobs
      WHERE id = ?
    `).bind(row.id).first();

    return efVmJson({
      ok: true,
      engine: "vm-job-claim-r1r2",
      job: claimed,
      time: now
    });
  }

  if (path === "/vm/jobs/complete" && request.method === "POST") {
    const body = await efVmReadBody(request);
    const jobId = String(body.job_id || body.id || "");
    const status = body.status === "failed" ? "failed" : "completed";
    const resultJson = JSON.stringify(body.result || {});
    const error = body.error ? String(body.error).slice(0, 4000) : null;

    if (!jobId) {
      return efVmJson({ ok: false, error: "missing_job_id" }, 400);
    }

    await env.RUNTIME_DB.prepare(`
      UPDATE vm_exec_jobs
      SET status = ?,
          result_json = ?,
          error = ?,
          completed_at = ?,
          updated_at = ?
      WHERE id = ?
    `).bind(status, resultJson, error, now, now, jobId).run();

    const row = await env.RUNTIME_DB.prepare(`
      SELECT *
      FROM vm_exec_jobs
      WHERE id = ?
    `).bind(jobId).first();

    return efVmJson({
      ok: true,
      engine: "vm-job-complete-r1r2",
      job: row,
      time: now
    });
  }

  return efVmJson({ ok: false, error: "vm_job_route_not_found", path }, 404);
}

function efVmCoreResponses() {
  return {
    "200": { description: "Success" },
    "400": { description: "Bad request" },
    "401": { description: "Unauthorized" },
    "404": { description: "Not found" },
    "500": { description: "Runtime error" }
  };
}

function efVmCoreRequestSchema() {
  return {
    type: "object",
    description: "Execution Fabric request body. Use fields relevant to the selected operation.",
    properties: {
      agent_id: { type: "string", description: "Existing agent identifier." },
      topic: { type: "string", description: "Research or execution topic." },
      urls: { type: "array", items: { type: "string" }, description: "URL list." },
      targets: { type: "array", items: { type: "string" }, description: "Target list." },
      steps: {
        type: "array",
        description: "Workflow steps.",
        items: {
          type: "object",
          properties: {
            tool: { type: "string" },
            input: { type: "object", properties: {}, additionalProperties: true }
          },
          additionalProperties: true
        }
      },
      command: {
        type: "string",
        description: "VM executor command. Allowed: status, dry_run, list_reports, runtime_tree, ef_final_status, ipbl_source_audit, shell_exec. For shell_exec, pass args.cmd, args.cwd, and args.timeout through vmJobCreate."
      },
      args: { type: "object", properties: {}, additionalProperties: true },
      job_id: { type: "string", description: "VM executor job id." },
      note: { type: "string", description: "Operator note." },
      reason: { type: "string", description: "Bounded operator reason for cancel or recovery." },
      force: { type: "boolean", description: "Force cancellation of a running job. Use only with explicit authorization." },
      stale_after_seconds: { type: "integer", minimum: 60, maximum: 86400, description: "Age threshold for stale running-job recovery." },
      timeout_ms: { type: "integer", minimum: 1000, maximum: 600000, description: "Job timeout metadata in milliseconds." },
      limit: { type: "integer", description: "Maximum rows/items to return." },
      max_bytes: { type: "integer", description: "Maximum bytes to return." },
      node_id: { type: "string" },
      node_key: { type: "string" },
      node_type: { type: "string" },
      label: { type: "string" },
      source_node_id: { type: "string" },
      target_node_id: { type: "string" },
      edge_type: { type: "string" },
      graph_id: { type: "string" },
      project_id: { type: "string" },
      start_node_id: { type: "string", description: "Starting graph node id." },
      depth: { type: "integer", description: "Traversal depth." },
      hops: { type: "integer", description: "Traversal hop count." },
      iterations: { type: "integer", description: "Algorithm iteration count." },
      damping: { type: "number", description: "PageRank damping factor." },
      state: { type: "string", description: "Issue, pull request, or release state." },
      max_files: { type: "integer", description: "Maximum repository files to inspect." },
      skill_id: { type: "string", description: "Skill package id." },
      actions: { type: "array", items: { type: "string" }, description: "Action names." },
      inputs: { type: "object", properties: {}, additionalProperties: true },
      outputs: { type: "object", properties: {}, additionalProperties: true },
      guardrails: { type: "array", items: { type: "string" }, description: "Guardrail names." },
      key: { type: "string", description: "Generic key." },
      nodes: { type: "array", items: { type: "object", properties: {}, additionalProperties: true } },
      edges: { type: "array", items: { type: "object", properties: {}, additionalProperties: true } },
      artifact_key: { type: "string" },
      title: { type: "string" },
      audit_type: { type: "string" },
      repo_url: { type: "string" },
      branch: { type: "string" },
      slug: { type: "string" },
      name: { type: "string" },
      version: { type: "string" },
      description: { type: "string" },
      group: { type: "string", description: "Grouped router domain." },
      action: { type: "string", description: "Action name within the selected grouped router." },
      input: { type: "object", description: "Payload forwarded to the selected internal route.", properties: {}, additionalProperties: true },
      metadata: { type: "object", properties: {}, additionalProperties: true }
    },
    additionalProperties: true
  };
}

function efVmCorePost(operationId) {
  const schema = operationId === "createAgent"
    ? efAgentCreateRequestSchema()
    : efVmCoreRequestSchema();
  return {
    post: {
      operationId,
      responses: efVmCoreResponses(),
      requestBody: {
        required: false,
        content: {
          "application/json": {
            schema
          }
        }
      }
    }
  };
}

function efVmCoreGet(operationId) {
  return {
    get: {
      operationId,
      responses: efVmCoreResponses()
    }
  };
}

function efVmGptCoreOpenApi30() {
  return {
    openapi: "3.1.0",
    info: {
      title: "Mellonelay Execution Fabric GPT Core",
      version: "3.2.0-job-recovery-v1",
      description: "GPT Builder compatible schema with VM job recovery, ledger status, bounded cancellation, and shell_exec support."
    },
    servers: [{ url: "https://worker.mloneslot99.com" }],
    components: {
      schemas: {},
      securitySchemes: {
        bearerAuth: { type: "http", scheme: "bearer" }
      }
    },
    security: [{ bearerAuth: [] }],
    paths: {
      "/health": efVmCoreGet("healthCheck"),
      "/agent/create": efVmCorePost("createAgent"),
      "/research/run": efVmCorePost("runResearch"),
      "/research/list": efVmCoreGet("listResearch"),
      "/workflow/run": efVmCorePost("runWorkflow"),
      "/workflow/list": efVmCoreGet("listWorkflows"),

      "/graph/status": efVmCoreGet("graphStatus"),
      "/graph/node/upsert": efVmCorePost("graphNodeUpsertV2"),
      "/graph/edge/upsert": efVmCorePost("graphEdgeUpsertV2"),
      "/graph/import": efVmCorePost("graphImportV2"),
      "/graph/export": efVmCorePost("graphExportV2"),
      "/graph/k-hop": efVmCorePost("graphKHopV3"),
      "/graph/degree-summary": efVmCorePost("graphDegreeSummaryV3"),
      "/graph/pagerank-lite": efVmCorePost("graphPageRankLiteV3"),
      "/graph/impact-report": efVmCorePost("graphImpactReportV3"),

      "/repo/crawl-v2": efVmCorePost("repoCrawlV2"),
      "/repo/file-index": efVmCorePost("repoFileIndexV2"),
      "/repo/dependency-scan-v3": efVmCorePost("repoDependencyScanV3"),

      "/skill/forge-v2": efVmCorePost("skillForgeV2"),
      "/skill/artifacts": efVmCorePost("skillArtifactsV2"),
      "/skill/validate-v3": efVmCorePost("skillValidateV3"),
      "/skill/export-bundle-v3": efVmCorePost("skillExportBundleV3"),
      "/skill/install-plan-v3": efVmCorePost("skillInstallPlanV3"),

      "/ops/audit": efVmCorePost("opsAuditV2"),
      "/ops/artifact-get-v3": efVmCorePost("opsArtifactGetV3"),
      "/ops/final-status-v3": efVmCoreGet("opsFinalStatusV3"),

      "/vm/jobs/create": efVmCorePost("vmJobCreate"),
      "/vm/jobs/get": efVmCorePost("vmJobGet"),
      "/vm/jobs/list": efVmCorePost("vmJobList"),
      "/vm/jobs/cancel": efVmCorePost("vmJobCancel"),
      "/vm/jobs/recover": efVmCorePost("vmJobRecover"),
      "/vm/executor/status": efVmCorePost("vmExecutorStatus")
    }
  };
}



const EF_GROUPED_ROUTES = {
  graph: {
    status: ["GET", "/graph/status"],
    node_upsert: ["POST", "/graph/node/upsert"],
    edge_upsert: ["POST", "/graph/edge/upsert"],
    import: ["POST", "/graph/import"],
    export: ["POST", "/graph/export"],
    k_hop: ["POST", "/graph/k-hop"],
    degree_summary: ["POST", "/graph/degree-summary"],
    pagerank_lite: ["POST", "/graph/pagerank-lite"],
    impact_report: ["POST", "/graph/impact-report"],
    query: ["POST", "/graph/query"],
    path: ["POST", "/graph/path"],
    explain: ["POST", "/graph/explain"],
    report_v2: ["POST", "/graph/report-v2"]
  },
  repo: {
    crawl_v2: ["POST", "/repo/crawl-v2"],
    file_index: ["POST", "/repo/file-index"],
    dependency_scan_v3: ["POST", "/repo/dependency-scan-v3"],
    runs: ["GET", "/repo/runs"],
    issues_v3: ["POST", "/repo/issues-v3"],
    releases_v3: ["POST", "/repo/releases-v3"],
    prs_v3: ["POST", "/repo/prs-v3"]
  },
  skill: {
    forge_v2: ["POST", "/skill/forge-v2"],
    artifacts: ["POST", "/skill/artifacts"],
    validate_v3: ["POST", "/skill/validate-v3"],
    export_bundle_v3: ["POST", "/skill/export-bundle-v3"],
    install_plan_v3: ["POST", "/skill/install-plan-v3"],
    list: ["GET", "/skill/list"]
  },
  ops: {
    audit_v2: ["POST", "/ops/audit"],
    artifact_get_v3: ["POST", "/ops/artifact-get-v3"],
    final_status_v3: ["GET", "/ops/final-status-v3"],
    status: ["GET", "/ops/status"],
    event: ["POST", "/ops/event"],
    events: ["GET", "/ops/events"],
    recovery_snapshot: ["POST", "/ops/recovery-snapshot"],
    artifacts_v2: ["POST", "/ops/artifacts"],
    scheduled_baseline_v2: ["POST", "/ops/scheduled-baseline"],
    rollback_index_list_v2: ["GET", "/ops/rollback-index"],
    rollback_index_record_v2: ["POST", "/ops/rollback-index"],
    self_test_v2: ["GET", "/ops/self-test-v2"],
    scheduled_run_v3: ["POST", "/ops/scheduled-run-v3"],
    recovery_drill_v3: ["POST", "/ops/recovery-drill-v3"]
  },
  vm: {
    create: ["POST", "/vm/jobs/create"],
    get: ["POST", "/vm/jobs/get"],
    list: ["POST", "/vm/jobs/list"],
    cancel: ["POST", "/vm/jobs/cancel"],
    recover: ["POST", "/vm/jobs/recover"],
    executor_status: ["POST", "/vm/executor/status"]
  }
};

async function efGroupedRouteDispatch(request, env, ctx, group) {
  if (!efVmAuthorized(request, env)) {
    return efVmUnauthorized();
  }
  const body = await efVmReadBody(request);
  const action = String(body.action || "").trim();
  const groupMap = EF_GROUPED_ROUTES[group] || {};
  const target = groupMap[action];
  if (!target) {
    return efVmJson({
      ok: false,
      error: "grouped_action_not_allowed",
      group,
      action,
      allowed_actions: Object.keys(groupMap)
    }, 400);
  }

  const [method, path] = target;
  const forwardedInput = body.input && typeof body.input === "object" ? body.input : {};
  const headers = new Headers(request.headers);
  headers.set("content-type", "application/json");
  const forwarded = new Request(new URL(path, request.url).toString(), {
    method,
    headers,
    body: method === "GET" ? undefined : JSON.stringify(forwardedInput)
  });

  if (path.startsWith("/vm/jobs/") || path === "/vm/executor/status") {
    return efVmHandleJobRequest(forwarded, env);
  }
  if (engineV3 && typeof engineV3.fetch === "function") {
    const response = await engineV3.fetch(forwarded, env, ctx);
    if (response) return response;
  }
  if (platformV2 && typeof platformV2.fetch === "function") {
    return platformV2.fetch(forwarded, env, ctx);
  }
  return efVmJson({ ok: false, error: "grouped_dispatch_unavailable", group, action, path }, 500);
}

function efGroupedRouterPost(operationId, group, actions) {
  return {
    post: {
      operationId,
      description: `Dispatch a verified ${group} action through the Execution Fabric grouped router.`,
      responses: efVmCoreResponses(),
      requestBody: {
        required: true,
        content: {
          "application/json": {
            schema: {
              type: "object",
              required: ["action"],
              properties: {
                action: {
                  type: "string",
                  enum: actions,
                  description: `Allowed ${group} sub-operation.`
                },
                input: {
                  type: "object",
                  description: "Payload for the selected sub-operation.",
                  properties: {},
                  additionalProperties: true
                }
              },
              additionalProperties: false
            }
          }
        }
      }
    }
  };
}

function efVmGptGroupedOpenApi() {
  return {
    openapi: "3.1.0",
    info: {
      title: "Mellonelay Execution Fabric GPT Grouped Router",
      version: "3.4.1-grouped-router-enum-v1",
      description: "GPT Builder compatible schema below the 30-operation limit. Related platform operations are routed through grouped Graph, Repo, Skill, Ops, and VM dispatchers."
    },
    servers: [{ url: "https://worker.mloneslot99.com" }],
    components: {
      schemas: {},
      securitySchemes: { bearerAuth: { type: "http", scheme: "bearer" } }
    },
    security: [{ bearerAuth: [] }],
    paths: {
      "/health": efVmCoreGet("healthCheck"),
      "/agent/create": efVmCorePost("createAgent"),
      "/research/run": efVmCorePost("runResearch"),
      "/research/list": efVmCoreGet("listResearch"),
      "/workflow/run": efVmCorePost("runWorkflow"),
      "/workflow/list": efVmCoreGet("listWorkflows"),
      "/router/graph": efGroupedRouterPost("graphRouter", "graph", Object.keys(EF_GROUPED_ROUTES.graph)),
      "/router/repo": efGroupedRouterPost("repoRouter", "repo", Object.keys(EF_GROUPED_ROUTES.repo)),
      "/router/skill": efGroupedRouterPost("skillRouter", "skill", Object.keys(EF_GROUPED_ROUTES.skill)),
      "/router/ops": efGroupedRouterPost("opsRouter", "ops", Object.keys(EF_GROUPED_ROUTES.ops)),
      "/router/vm": efGroupedRouterPost("vmRouter", "vm", Object.keys(EF_GROUPED_ROUTES.vm))
    }
  };
}

function efVmGptFullOpenApi() {
  const core = efVmGptCoreOpenApi30();
  return {
    ...core,
    info: {
      title: "Mellonelay Execution Fabric GPT Full Surface",
      version: "3.3.0-full-surface-v1",
      description: "GPT Builder compatible full verified surface. Superseded legacy aliases and executor-internal claim/complete routes are excluded."
    },
    paths: {
      ...core.paths,
      "/graph/query": efVmCorePost("graphQuery"),
      "/graph/path": efVmCorePost("graphPath"),
      "/graph/explain": efVmCorePost("graphExplain"),
      "/graph/report-v2": efVmCorePost("graphReportV2"),
      "/repo/runs": efVmCoreGet("repoRuns"),
      "/skill/list": efVmCoreGet("skillList"),
      "/ops/status": efVmCoreGet("opsStatus"),
      "/ops/event": efVmCorePost("opsEvent"),
      "/ops/recovery-snapshot": efVmCorePost("opsRecoverySnapshot"),
      "/ops/events": efVmCoreGet("opsEvents"),
      "/ops/artifacts": efVmCorePost("opsArtifactsV2"),
      "/ops/scheduled-baseline": efVmCorePost("opsScheduledBaselineV2"),
      "/ops/rollback-index": {
        get: efVmCoreGet("opsRollbackIndexListV2").get,
        post: efVmCorePost("opsRollbackIndexRecordV2").post
      },
      "/ops/self-test-v2": efVmCoreGet("opsSelfTestV2"),
      "/repo/issues-v3": efVmCorePost("repoIssuesV3"),
      "/repo/releases-v3": efVmCorePost("repoReleasesV3"),
      "/repo/prs-v3": efVmCorePost("repoPRsV3"),
      "/ops/scheduled-run-v3": efVmCorePost("opsScheduledRunV3"),
      "/ops/recovery-drill-v3": efVmCorePost("opsRecoveryDrillV3")
    }
  };
}

/* ===== EF_VM_EXEC_BRIDGE_R1R2_END ===== */




// EF_FETCH_AND_STORE_V1
async function efSha256Hex(input) {
  const data = typeof input === "string" ? new TextEncoder().encode(input) : input;
  const digest = await crypto.subtle.digest("SHA-256", data);
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

function efUtcDateKey() {
  return new Date().toISOString().slice(0, 10);
}

function efSelectR2Bucket(env) {
  const preferred = [
    "FIXTURE_BUCKET",
    "IPBL_FIXTURE_BUCKET",
    "IPBL_FIXTURES",
    "FIXTURES_BUCKET",
    "R2_BUCKET",
    "ARTIFACT_BUCKET",
    "EF_R2",
    "BUCKET",
  ];
  for (const name of preferred) {
    const value = env && env[name];
    if (value && typeof value.put === "function" && typeof value.get === "function") {
      return { name, bucket: value };
    }
  }
  for (const [name, value] of Object.entries(env || {})) {
    if (value && typeof value.put === "function" && typeof value.get === "function") {
      return { name, bucket: value };
    }
  }
  return null;
}

function efFetchAndStoreAllowedTarget(target) {
  return target.protocol === "https:" && target.hostname === "api1.ipbl.pro";
}

async function efHandleFetchAndStore(request, env) {
  if (request.method !== "POST") {
    return Response.json({ ok: false, error: "METHOD_NOT_ALLOWED" }, { status: 405 });
  }

  let input;
  try {
    input = await request.json();
  } catch (_) {
    return Response.json({ ok: false, error: "INVALID_JSON" }, { status: 400 });
  }

  if (!input || typeof input.url !== "string" || !input.url.trim()) {
    return Response.json({ ok: false, error: "MISSING_URL" }, { status: 400 });
  }

  let target;
  try {
    target = new URL(input.url);
  } catch (_) {
    return Response.json({ ok: false, error: "INVALID_URL" }, { status: 400 });
  }

  if (!efFetchAndStoreAllowedTarget(target)) {
    return Response.json({ ok: false, error: "TARGET_NOT_ALLOWED", allowedHost: "api1.ipbl.pro" }, { status: 403 });
  }

  const selected = efSelectR2Bucket(env);
  if (!selected) {
    return Response.json({ ok: false, error: "R2_BUCKET_BINDING_NOT_FOUND" }, { status: 500 });
  }

  const startedAt = Date.now();
  const upstream = await fetch(target.toString(), {
    method: "GET",
    headers: {
      accept: "application/json,text/plain,*/*",
      "user-agent": "Mellonelay-Execution-Fabric-WorkerFetch/1.0",
      "cache-control": "no-cache",
    },
    cf: { cacheTtl: 0, cacheEverything: false },
  });

  const raw = await upstream.arrayBuffer();
  const bytes = new Uint8Array(raw);
  const hash = await efSha256Hex(bytes);
  const date = efUtcDateKey();
  const prefix = typeof input.r2Prefix === "string" && input.r2Prefix.trim() ? input.r2Prefix.replace(/^\/+|\/+$/g, "") : "fixtures";
  const key = `${prefix}/${date}/${hash}.json`;
  const metaKey = `${key}.meta.json`;
  const contentType = upstream.headers.get("content-type") || "application/octet-stream";
  const fetchedAt = new Date().toISOString();
  const meta = {
    sourceUrl: target.toString(),
    fetchedAt,
    httpStatus: upstream.status,
    contentType,
    bytes: bytes.byteLength,
    sha256: hash,
    r2Key: key,
    metaKey,
    r2Binding: selected.name,
    latencyMs: Date.now() - startedAt,
  };

  await selected.bucket.put(key, raw, {
    httpMetadata: { contentType },
    customMetadata: {
      sourceUrl: target.toString(),
      fetchedAt,
      httpStatus: String(upstream.status),
      sha256: hash,
    },
  });
  await selected.bucket.put(metaKey, JSON.stringify(meta, null, 2), {
    httpMetadata: { contentType: "application/json; charset=utf-8" },
  });

  return Response.json({ ok: true, ...meta });
}


// EF_IPBL_PROXY_V1
const EF_IPBL_PROXY_ALLOWED_PATHS = new Set([
  "calendar",
  "calendar/online",
  "games/game",
  "box-score",
  "team/games",
  "divisions/tree",
  "player/best",
]);

function efIpblProxyHeaders(contentType, upstreamStatus) {
  return {
    "content-type": contentType || "application/json; charset=utf-8",
    "cache-control": "no-store, max-age=0",
    "access-control-allow-origin": "*",
    "access-control-allow-methods": "GET, OPTIONS",
    "access-control-allow-headers": "content-type, accept",
    "x-ipbl-source": "api1.ipbl.pro",
    "x-ipbl-upstream-status": String(upstreamStatus),
    "x-content-type-options": "nosniff",
  };
}

async function efHandleIpblProxy(request) {
  if (request.method === "OPTIONS") {
    return new Response(null, { status: 204, headers: efIpblProxyHeaders("text/plain", 204) });
  }
  if (request.method !== "GET") {
    return Response.json({ ok: false, error: "METHOD_NOT_ALLOWED" }, {
      status: 405,
      headers: efIpblProxyHeaders("application/json; charset=utf-8", 405),
    });
  }

  const incoming = new URL(request.url);
  const prefix = "/ipbl-proxy/";
  const relativePath = decodeURIComponent(incoming.pathname.slice(prefix.length)).replace(/^\/+|\/+$/g, "");
  if (!EF_IPBL_PROXY_ALLOWED_PATHS.has(relativePath)) {
    return Response.json({
      ok: false,
      error: "IPBL_PATH_NOT_ALLOWED",
      allowedPaths: [...EF_IPBL_PROXY_ALLOWED_PATHS],
    }, {
      status: 403,
      headers: efIpblProxyHeaders("application/json; charset=utf-8", 403),
    });
  }

  const target = new URL(`https://api1.ipbl.pro/${relativePath}`);
  target.search = incoming.search;
  const startedAt = Date.now();
  try {
    const upstream = await fetch(target.toString(), {
      method: "GET",
      headers: {
        accept: request.headers.get("accept") || "application/json,text/plain,*/*",
        "user-agent": "Mellonelay-IPBL-Official-Proxy/1.0",
        "cache-control": "no-cache",
      },
      cf: { cacheTtl: 0, cacheEverything: false },
    });
    const body = await upstream.arrayBuffer();
    const headers = efIpblProxyHeaders(upstream.headers.get("content-type"), upstream.status);
    headers["x-ipbl-latency-ms"] = String(Date.now() - startedAt);
    return new Response(body, { status: upstream.status, headers });
  } catch (error) {
    return Response.json({
      ok: false,
      error: "IPBL_SOURCE_UNAVAILABLE",
      message: error instanceof Error ? error.message : String(error),
    }, {
      status: 502,
      headers: efIpblProxyHeaders("application/json; charset=utf-8", 502),
    });
  }
}

export default {
  async fetch(request, env, ctx) {
    const efVmBridgeUrl = new URL(request.url);
    // EF_IPBL_PROXY_V1_TOP_ROUTE
    if (efVmBridgeUrl.pathname.startsWith("/ipbl-proxy/")) {
      return efHandleIpblProxy(request);
    }
    // EF_FETCH_AND_STORE_V1_TOP_ROUTE
    if (efVmBridgeUrl.pathname === "/fetch-and-store") {
      return efHandleFetchAndStore(request, env);
    }
    if (efVmBridgeUrl.pathname === "/openapi-gpt-grouped.json") {
      return efVmJson(efVmGptGroupedOpenApi());
    }
    if (efVmBridgeUrl.pathname.startsWith("/router/")) {
      const group = efVmBridgeUrl.pathname.split("/")[2] || "";
      return efGroupedRouteDispatch(request, env, ctx, group);
    }
    if (efVmBridgeUrl.pathname === "/openapi-gpt-full.json") {
      return efVmJson(efVmGptFullOpenApi());
    }
    if (efVmBridgeUrl.pathname === "/openapi-gpt-core.json") {
      return efVmJson(efVmGptCoreOpenApi30());
    }
    if (efVmBridgeUrl.pathname.startsWith("/vm/jobs/") || efVmBridgeUrl.pathname === "/vm/executor/status") {
      return efVmHandleJobRequest(request, env);
    }


    const efGptSchemaUrl = new URL(request.url);
    if (efGptSchemaUrl.pathname === "/openapi-gpt-core.json") {
      return json(efGptCoreOpenApi30());
    }

    if (engineV3 && typeof engineV3.fetch === "function") {
      const response = await engineV3.fetch(request, env, ctx);
      if (response) return response;
    }

    if (platformV2 && typeof platformV2.fetch === "function") {
      return platformV2.fetch(request, env, ctx);
    }

    return json({
      ok: false,
      error: "platform_v2_fetch_missing"
    }, 500);
  },

  async queue(batch, env, ctx) {
    if (platformV2 && typeof platformV2.queue === "function") {
      return platformV2.queue(batch, env, ctx);
    }
  },

  async scheduled(controller, env, ctx) {
    if (platformV2 && typeof platformV2.scheduled === "function") {
      return platformV2.scheduled(controller, env, ctx);
    }
  }
};
