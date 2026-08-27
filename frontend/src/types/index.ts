export interface ParsedField {
  path: string;
  name: string;
  value: unknown;
  type: string;
  sample?: string;
}

export interface ClassSuggestion {
  name: string;
  caption: string;
  confidence: number;
  description: string;
  uid: number;
  category_uid: number;
  category_name: string;
}

export interface CaseMapping {
  source_field: string;
  target_field: string;
  mappings: Record<string, number>;
  default_unknown: number;
  default_other: number;
}

export interface FieldMapping {
  log_field: string;
  ocsf_field: string;
  ocsf_type: string;
  requirement: string;
  confidence: string;
  is_array: boolean;
  object_type?: string;
  case_statement?: CaseMapping;
  static_value?: unknown;
  children?: FieldMapping[];
  enum_values?: Record<string, string>;
  sibling_field?: string;
  profiles?: string[];
}

export interface VersionInfo {
  version: string;
}

export interface AnalyzeResponse {
  fields: ParsedField[];
  is_valid_json: boolean;
  parse_error?: string;
}

export interface DetectResponse {
  suggestions: ClassSuggestion[];
}

export interface SuggestMappingsResponse {
  class_name: string;
  class_caption: string;
  mappings: FieldMapping[];
  unmapped_fields: string[];
}

export interface GenerateOutputResponse {
  ocsf_json: Record<string, unknown>;
  sql_case_statements: Record<string, string>;
}

export interface ClassAttribute {
  name: string;
  type: string;
  requirement: string;
  is_array: boolean;
  object_type?: string;
  caption: string;
  sibling?: string;
  has_enum: boolean;
}

export interface ClassDetail {
  class: Record<string, unknown>;
  attributes: ClassAttribute[];
}
