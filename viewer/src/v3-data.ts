import type { Model, Raw } from './types';

export type Quantity = Raw & { id: string; value?: number; unit?: string; tolerance?: Raw };
export type Truth = Raw & {
  id: string;
  choice: Raw;
  volume: number;
  feasible: boolean;
  metrics: Record<string, Raw>;
  utilizations: Record<string, number>;
  models?: Record<string, Model>;
  primarySections?: Model['sections'];
  primaryLoadCases?: Model['load_cases'];
  upperSections?: Model['sections'];
  upperLoadCases?: Model['load_cases'];
  combinedSections?: Model['sections'];
  combinedLoadCases?: Model['load_cases'];
};
export type V3Reference = Raw & {
  model?: Model;
  requests?: Quantity[];
  derived?: { id: string; operation: string; operands: string[]; unit: string }[];
  scenarios?: { id: string; model: Model; metrics: Record<string, Raw>; selections: Raw[] }[];
  primaryTemplate?: Model;
  upperTemplate?: Model;
  combinedTemplate?: Model;
  truths?: Truth[];
  optimalDesigns?: string[];
  leastViolationDesigns?: string[];
  catalog?: Raw[];
  designGroups?: Raw[];
  constraints?: Raw[];
  tolerance?: Raw;
};

// A design uses the recorded sections AND loads (including gravity and transfers).
export function projectModels(reference: V3Reference, truth?: Truth): [string, Model][] {
  const models: [string, Model][] = [];
  if (truth?.models)
    return Object.entries(truth.models).map(([role, model]) => [`${role} · ${truth.id}`, model]);
  for (const [key, label] of [
    ['primary', '主结构'],
    ['upper', '上部结构'],
    ['combined', '刚接组合'],
  ] as const) {
    const template = reference[`${key}Template`];
    if (!template) continue;
    // Rigid projects only record the solved combined model; component views remain templates.
    const applied = truth?.[`${key}Sections`] && truth?.[`${key}LoadCases`];
    models.push([
      `${label} · ${applied ? truth.id : '模板'}`,
      {
        ...template,
        sections: applied ? truth[`${key}Sections`]! : template.sections,
        load_cases: applied ? truth[`${key}LoadCases`]! : template.load_cases,
      },
    ]);
  }
  return models;
}
