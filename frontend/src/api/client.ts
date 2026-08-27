import type {
  AnalyzeResponse,
  DetectResponse,
  SuggestMappingsResponse,
  GenerateOutputResponse,
  ParsedField,
  FieldMapping,
} from '../types';

const BASE = '/api';

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${url}`, {
    headers: { 'Content-Type': 'application/json', ...options?.headers },
    ...options,
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(`API Error (${res.status}): ${err}`);
  }
  return res.json();
}

export async function getVersions(): Promise<string[]> {
  const data = await request<{ versions: string[] }>('/versions');
  return data.versions;
}

export async function getClasses(version: string): Promise<{ name: string; caption: string }[]> {
  const data = await request<{ classes: { name: string; caption: string }[] }>(`/${version}/classes`);
  return data.classes;
}

export async function getClassDetail(version: string, className: string) {
  return request<{ class: Record<string, unknown>; attributes: import('../types').ClassAttribute[] }>(
    `/${version}/class/${className}`
  );
}

export async function analyzeLog(logSample: string): Promise<AnalyzeResponse> {
  return request<AnalyzeResponse>('/analyze', {
    method: 'POST',
    body: JSON.stringify({ log_sample: logSample }),
  });
}

export async function detectClass(logSample: string, version?: string): Promise<DetectResponse> {
  const url = version ? `/detect-class/${version}` : '/detect-class';
  return request<DetectResponse>(url, {
    method: 'POST',
    body: JSON.stringify({ log_sample: logSample }),
  });
}

export async function suggestMappings(
  version: string,
  className: string,
  profiles: string[],
  fields: ParsedField[]
): Promise<SuggestMappingsResponse> {
  return request<SuggestMappingsResponse>('/suggest-mappings', {
    method: 'POST',
    body: JSON.stringify({ version, class_name: className, profiles, fields }),
  });
}

export async function generateOutput(
  version: string,
  className: string,
  profiles: string[],
  mappings: FieldMapping[]
): Promise<GenerateOutputResponse> {
  return request<GenerateOutputResponse>('/generate-output', {
    method: 'POST',
    body: JSON.stringify({ version, class_name: className, profiles, mappings }),
  });
}
