import { useState } from 'react';
import { createRoot } from 'react-dom/client';
import Scene from './scene';
import DrawingPreview from './drawing';
import { exactJson } from './research-response';
import { projectModels } from './v3-data';
import type { V3Reference } from './v3-data';
import type { Raw, Model } from './types';
import './styles.css';

const text = (value: unknown): string =>
  value == null ? '—' : typeof value === 'object' ? exactJson(value) : String(value);
function Json({ label, value }: { label: string; value: unknown }) {
  return value == null ? null : (
    <details>
      <summary>{label}</summary>
      <pre>{exactJson(value, 2)}</pre>
    </details>
  );
}
function Table({ rows: input, columns }: { rows: Raw[] | Raw; columns?: string[] }) {
  const rows: Raw[] = Array.isArray(input)
    ? input
    : Object.entries(input || {}).map(([id, value]) => ({ id, value }));
  if (!rows.length) return <p className="muted">无记录</p>;
  const keys = columns || [...new Set(rows.flatMap((row) => Object.keys(row)))];
  return (
    <div className="v3-table">
      <table>
        <thead>
          <tr>
            {keys.map((k) => (
              <th key={k}>{k}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i}>
              {keys.map((k) => (
                <td key={k}>{text(row[k])}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
const metrics = (values: Record<string, Raw>, tolerance?: Raw) =>
  Object.entries(values).map(([id, value]) => ({
    id,
    ...value,
    ...(tolerance
      ? {
          tolerance: {
            absolute: tolerance[value.unit === 'm' ? 'displacementAbsolute' : 'forceAbsolute'],
            relative: tolerance.relative,
          },
        }
      : {}),
  }));
function ModelView({ model, name }: { model: Model; name: string }) {
  return (
    <>
      <Scene model={model} name={name} locale="zh" />
      <p className="muted">
        单位制：{model.unit_system}；坐标与自由度：{text(model.coordinate_system)}
        。荷载箭头为示意，以原始字段为准。
      </p>
      <details>
        <summary>荷载、支座与模型属性</summary>
        <h4>支座（restraints 顺序见坐标与自由度）</h4>
        <Table rows={model.nodes.filter((n) => n.restraints?.some(Boolean))} />
        <h4>荷载</h4>
        <Table
          rows={model.load_cases.flatMap((c) =>
            (c.loads || []).map((load) => ({ case: c.id, ...load })),
          )}
        />
        <h4>组合</h4>
        <Table rows={model.load_combinations || []} />
        <h4>构件</h4>
        <Table rows={model.elements} />
        <h4>材料</h4>
        <Table rows={model.materials} />
        <h4>截面</h4>
        <Table rows={model.sections} />
        <Json label="完整模型 JSON" value={model} />
      </details>
    </>
  );
}
function Reference({
  reference: r,
  name,
  derived,
}: {
  reference: V3Reference;
  name: string;
  derived: Raw[];
}) {
  const [scenarioIndex, setScenario] = useState(0);
  const [designId, setDesign] = useState(
    r.optimalDesigns?.[0] || r.leastViolationDesigns?.[0] || r.truths?.[0]?.id || '',
  );
  const [modelIndex, setModel] = useState(0);
  const scenario = r.scenarios?.[scenarioIndex];
  const truth = r.truths?.find((t) => t.id === designId);
  const models: [string, Model][] = r.model
    ? [['标准模型', r.model]]
    : scenario
      ? [[scenario.id, scenario.model]]
      : projectModels(r, truth);
  const selectedModel = models[modelIndex] || models[0];
  const requests = [...(r.requests || []), ...derived];
  return (
    <div className="v3-reference">
      {r.scenarios && (
        <>
          <label>
            场景{' '}
            <select
              aria-label="场景"
              value={scenarioIndex}
              onChange={(e) => {
                setScenario(Number(e.target.value));
                setModel(0);
              }}
            >
              {r.scenarios.map((s, i) => (
                <option key={s.id} value={i}>
                  {s.id}
                </option>
              ))}
            </select>
          </label>
          <h4>各场景参考结果</h4>
          <Table
            rows={r.scenarios.flatMap((s) =>
              metrics(s.metrics, r.tolerance).map((m) => ({ scenario: s.id, ...m })),
            )}
          />
          {r.scenarios.length === 2 && (
            <>
              <h4>场景相对变化（由参考绝对值计算）</h4>
              <Table
                rows={['uz', 'lateral', 'force'].map((id) => {
                  const [a, b] = r.scenarios!.map((s) => Math.abs(Number(s.metrics[id].value)));
                  return {
                    id,
                    from: r.scenarios![0].id,
                    to: r.scenarios![1].id,
                    formula: '(|b|-|a|)/|a|',
                    value: a ? (b - a) / a : undefined,
                    unit: '1',
                    tolerance: { absolute: 1e-7, relative: 1e-6 },
                  };
                })}
              />
            </>
          )}
          <Json
            label="场景容差与工况"
            value={{ tolerance: r.tolerance, selections: scenario?.selections }}
          />
        </>
      )}
      {r.truths && (
        <>
          <h4>构件目录</h4>
          <Table rows={r.catalog || []} />
          <h4>设计分组</h4>
          <Table rows={r.designGroups || []} />
          {Boolean(r.humanGroupNames) && (
            <>
              <h4>图纸分组对应</h4>
              <Table rows={r.humanGroupNames as Raw} />
            </>
          )}
          <h4>约束</h4>
          <Table rows={r.constraints || []} />
          <p>
            最优方案：{r.optimalDesigns?.join(', ') || '无可行方案'}；最小违约方案：
            {r.leastViolationDesigns?.join(', ')}；最小最大利用率：{text(r.minimumWorstUtilization)}
          </p>
          <p className="optimal-cost">
            最优造价：{text(r.optimumCost)} CNY；造价下界：{text(r.costLowerBound)}{' '}
            CNY；设计域大小：{text(r.designSpaceSize)}。
          </p>
          <Json
            label="最优造价、下界、完整设计域与控制条件"
            value={{
              optimumCost: r.optimumCost,
              costLowerBound: r.costLowerBound,
              designSpaceSize: r.designSpaceSize,
              constraints: r.constraints,
              minimumSectionWitness: r.minimumSectionWitness,
              humanMarks: r.humanMarks,
              minimumWitness: r.minimumWitness,
              optimizationProof: r.optimizationProof,
              codeConditions: r.codeConditions,
              codeValues: r.codeValues,
              prices: r.prices,
              humanGroupNames: r.humanGroupNames,
            }}
          />
          <h4>
            {r.truths.some((t) => t.models)
              ? '已存参考方案（完整设计域见下方证明）'
              : '全部设计组合（含可行与最优方案）'}
          </h4>
          <Table
            rows={r.truths.map((t) => ({
              id: t.id,
              choice: t.choice,
              feasible: t.feasible,
              optimal: r.optimalDesigns?.includes(t.id),
              cost: t.cost,
              volume: t.volume,
              volumeUnit: 'm³',
              ...t.utilizations,
            }))}
          />
          <label>
            方案{' '}
            <select
              aria-label="方案"
              value={designId}
              onChange={(e) => {
                setDesign(e.target.value);
                setModel(0);
              }}
            >
              {r.truths.map((t) => (
                <option key={t.id}>{t.id}</option>
              ))}
            </select>
          </label>
          <h4>当前方案参考值与控制位置</h4>
          <Table rows={metrics(truth!.metrics, r.tolerance)} />
          <Json
            label="容差、接口与设计要求"
            value={{
              tolerance: r.tolerance,
              interface: r.interface,
              requirements: r.requirements,
              combinedMapping: r.combinedMapping,
            }}
          />
          <Json label="当前方案详细参考（传力、各工况结果、截面与荷载）" value={truth} />
        </>
      )}
      {models.length > 1 && (
        <label>
          模型{' '}
          <select
            aria-label="模型"
            value={modelIndex}
            onChange={(e) => setModel(Number(e.target.value))}
          >
            {models.map(([label], i) => (
              <option key={label} value={i}>
                {label}
              </option>
            ))}
          </select>
        </label>
      )}
      {selectedModel && (
        <>
          <h4>{selectedModel[0]}</h4>
          <ModelView
            key={`${name}-${scenarioIndex}-${designId}-${modelIndex}`}
            model={selectedModel[1]}
            name={`${name}-${selectedModel[0]}`}
          />
        </>
      )}
      {requests.length > 0 && (
        <>
          <h4>请求的输出、参考值与原始容差</h4>
          <p className="muted">
            reportIds：{text(r.reportIds)}。数值保持符号与完整精度；每项容差按原始字段显示。
          </p>
          <Table
            rows={requests}
            columns={[
              'id',
              'value',
              'unit',
              'tolerance',
              'selection',
              'location',
              'component',
              'time',
              'path',
              'operation',
              'operands',
              'governingOperand',
            ]}
          />
        </>
      )}
      {Boolean(r.massRule) && r.model && (
        <>
          <h4>参与质量总和（由标准模型节点质量求和）</h4>
          <Table
            rows={[
              {
                id: 'massTotal',
                value: r.model.nodes.reduce(
                  (sum, n) => sum + ((n as unknown as { mass?: number }).mass || 0),
                  0,
                ),
                unit: 'tonne',
                tolerance: { absolute: 1e-8, relative: 1e-6 },
              },
            ]}
          />
        </>
      )}
      <Json
        label="分析参数、振型/质量与参考核验说明"
        value={{
          parameters: r.parameters,
          modalTruth: r.modalTruth,
          referenceChecks: r.referenceChecks,
          nativeReferenceBinding: r.nativeReferenceBinding,
          loadRules: r.loadRules,
          massRule: r.massRule,
        }}
      />
      <Json label="本轮完整标准答案 JSON" value={r} />
    </div>
  );
}
export function mountReference(
  host: HTMLElement,
  reference: V3Reference,
  name: string,
  derived: Raw[] = [],
) {
  const root = createRoot(host);
  root.render(<Reference reference={reference} name={name} derived={derived} />);
  return () => root.unmount();
}
export function mountDrawing(host: HTMLElement, url: string) {
  const root = createRoot(host);
  // DrawingPreview uses the existing data URL resolver; an absolute URL preserves subdirectory hosting.
  root.render(<DrawingPreview path={new URL(url, document.baseURI).href} locale="zh" />);
  return () => root.unmount();
}
