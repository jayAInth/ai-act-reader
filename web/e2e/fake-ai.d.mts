import type { Server } from "node:http";

type Body = { response_format: { json_schema: { schema: { properties: object } } } };
export function reply(kind: string, user: string): unknown;
export function kindOf(body: Body): "judge" | "write" | "check" | "correct";
export function server(): Server;
