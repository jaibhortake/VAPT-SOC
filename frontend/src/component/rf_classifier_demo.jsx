import React, { useMemo, useState, useCallback } from 'react';

function RfClassifierDemo({ onBack }) {
  const [rss, setRss] = useState(-25.0);
  const [stddev, setStddev] = useState(2.5);
  const [noise, setNoise] = useState(-30.0);
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);

  const rules = useMemo(() => ({
    rss_jamming_range: [-30.0, -20.0],
    stddev_threshold: 3.0,
    noise_jamming_range: [-32.0, -28.0],
    normal_stddev_min: 5.0,
  }), []);

  const applyRules = useCallback((r, s, n) => {
    const jamming_rule1 = (r >= rules.rss_jamming_range[0] && r <= rules.rss_jamming_range[1] && s <= rules.stddev_threshold);
    const jamming_rule2 = (n >= rules.noise_jamming_range[0] && n <= rules.noise_jamming_range[1]);
    const normal_rule1 = (s >= rules.normal_stddev_min);
    const normal_rule2 = (r < rules.rss_jamming_range[0] || r > rules.rss_jamming_range[1]);
    const rule_jamming = jamming_rule1 || jamming_rule2;
    const rule_normal = normal_rule1 || normal_rule2;
    let rule_confidence;
    let rule_prediction;
    if (rule_jamming && !rule_normal) {
      rule_confidence = 0.85; rule_prediction = 1;
    } else if (rule_normal && !rule_jamming) {
      rule_confidence = 0.80; rule_prediction = 0;
    } else {
      rule_confidence = 0.30; rule_prediction = 0;
    }
    return { prediction: rule_prediction, confidence: rule_confidence };
  }, [rules]);

  const simulateML = useCallback((r, s, n) => {
    let ml_score = 0;
    if (r >= -30 && r <= -20) ml_score += 0.3; else if (r < -35 || r > -15) ml_score -= 0.2;
    if (s < 2) ml_score += 0.4; else if (s > 8) ml_score -= 0.3; else if (s < 4) ml_score += 0.2;
    if (n >= -32 && n <= -28) ml_score += 0.2; else if (n < -35) ml_score -= 0.1;
    const ml_prob = Math.max(0.1, Math.min(0.9, 0.5 + ml_score));
    const ml_prediction = ml_prob > 0.5 ? 1 : 0;
    const ml_confidence = ml_prediction === 1 ? ml_prob : (1 - ml_prob);
    return { prediction: ml_prediction, confidence: ml_confidence };
  }, []);

  const predict = useCallback((r, s, n) => {
    const ruleResult = applyRules(r, s, n);
    const mlResult = simulateML(r, s, n);
    let final_prediction, final_confidence, method;
    if (ruleResult.confidence > 0.7) {
      final_prediction = ruleResult.prediction;
      final_confidence = ruleResult.confidence;
      method = 'Rule-based';
    } else {
      final_prediction = mlResult.prediction;
      final_confidence = mlResult.confidence;
      method = 'ML Model';
    }
    return { prediction: final_prediction, confidence: final_confidence, method, ruleConfidence: ruleResult.confidence, mlConfidence: mlResult.confidence };
  }, [applyRules, simulateML]);

  const setPreset = (type) => {
    const presets = {
      normal: { rss: -20.0, stddev: 8.5, noise: -33.0 },
      jamming: { rss: -25.0, stddev: 1.8, noise: -30.0 },
      borderline: { rss: -22.0, stddev: 4.2, noise: -31.5 },
    };
    const p = presets[type];
    setRss(p.rss); setStddev(p.stddev); setNoise(p.noise);
    setTimeout(() => classify(), 0);
  };

  const classify = () => {
    if (Number.isNaN(Number(rss)) || Number.isNaN(Number(stddev)) || Number.isNaN(Number(noise))) return;
    const res = predict(Number(rss), Number(stddev), Number(noise));
    setResult(res);
    setHistory(prev => [{ rss: Number(rss), stddev: Number(stddev), noise: Number(noise),
      classification: res.prediction === 1 ? 'jamming' : 'normal',
      classLabel: res.prediction === 1 ? 'JAMMING' : 'NORMAL',
      confidence: (res.confidence * 100).toFixed(1), method: res.method }, ...prev].slice(0, 10));
  };

  const classification = result ? (result.prediction === 1 ? 'jamming' : 'normal') : null;
  const confidencePct = result ? (result.confidence * 100).toFixed(1) : null;

  return (
    <div className="min-h-screen w-full flex items-center justify-center bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900">
      <div className="max-w-5xl w-full bg-white/10 backdrop-blur-xl border border-white/10 rounded-2xl p-6 text-slate-100">
        <div className="flex items-center justify-between mb-6">
          <h1 className="text-2xl font-bold">RF Signal Classifier</h1>
          <button onClick={onBack} className="px-4 py-2 bg-slate-700 hover:bg-slate-600 rounded-lg">Back</button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="bg-slate-900/60 rounded-xl p-5 border border-slate-700">
            <h2 className="text-lg font-semibold mb-4">Signal Parameters</h2>

            <div className="flex flex-wrap gap-2 mb-4">
              <button onClick={() => setPreset('normal')} className="px-3 py-1 rounded-full border border-blue-400 text-blue-300 hover:bg-blue-500/20">Normal</button>
              <button onClick={() => setPreset('jamming')} className="px-3 py-1 rounded-full border border-rose-400 text-rose-300 hover:bg-rose-500/20">Jamming</button>
              <button onClick={() => setPreset('borderline')} className="px-3 py-1 rounded-full border border-amber-400 text-amber-300 hover:bg-amber-500/20">Borderline</button>
            </div>

            <label className="block text-sm text-slate-300 mb-1">RSS (dBm)</label>
            <input type="number" value={rss} onChange={e => setRss(parseFloat(e.target.value))} className="w-full mb-3 px-3 py-2 rounded-lg bg-slate-800 border border-slate-700" />

            <label className="block text-sm text-slate-300 mb-1">RSS StdDev</label>
            <input type="number" value={stddev} onChange={e => setStddev(parseFloat(e.target.value))} className="w-full mb-3 px-3 py-2 rounded-lg bg-slate-800 border border-slate-700" />

            <label className="block text-sm text-slate-300 mb-1">Noise (dBm)</label>
            <input type="number" value={noise} onChange={e => setNoise(parseFloat(e.target.value))} className="w-full mb-4 px-3 py-2 rounded-lg bg-slate-800 border border-slate-700" />

            <button onClick={classify} className="w-full py-3 rounded-lg bg-gradient-to-r from-indigo-500 to-purple-500 hover:opacity-90 font-semibold">Classify Signal</button>
          </div>

          <div className="bg-slate-900/60 rounded-xl p-5 border border-slate-700">
            <h2 className="text-lg font-semibold mb-4">Classification Results</h2>
            {!result && (
              <div className="text-slate-400 text-center py-12">Click "Classify Signal" to see results</div>
            )}
            {result && (
              <div className={`rounded-lg p-4 ${classification === 'jamming' ? 'bg-rose-500/10 border-l-4 border-rose-400' : 'bg-emerald-500/10 border-l-4 border-emerald-400'}`}>
                <div className={`text-xl font-bold mb-2 ${classification === 'jamming' ? 'text-rose-300' : 'text-emerald-300'}`}>
                  {classification === 'jamming' ? '🚨 JAMMING DETECTED' : '✅ NORMAL SIGNAL'}
                </div>
                <div className="mb-2">Confidence: {confidencePct}%</div>
                <div className="w-full h-3 bg-slate-800 rounded overflow-hidden">
                  <div className={`${classification === 'jamming' ? 'bg-rose-500' : 'bg-emerald-500'} h-3`} style={{ width: `${confidencePct}%` }} />
                </div>
                <div className="text-sm text-slate-300 mt-3">
                  <div><strong>Method:</strong> {result.method}</div>
                  <div><strong>Input:</strong> RSS: {rss} dBm, StdDev: {stddev}, Noise: {noise} dBm</div>
                  <div className="mt-1"><small>Rule Confidence: {(result.ruleConfidence * 100).toFixed(1)}% | ML Confidence: {(result.mlConfidence * 100).toFixed(1)}%</small></div>
                </div>
              </div>
            )}
          </div>
        </div>

        <div className="mt-6">
          <h3 className="text-lg font-semibold mb-3">📈 Classification History</h3>
          {history.length === 0 && (
            <div className="text-slate-400 text-center py-6">No classifications yet</div>
          )}
          {history.map((h, idx) => (
            <div key={idx} className="flex items-center justify-between bg-slate-900/60 border border-slate-700 rounded-lg p-3 mb-2 text-sm">
              <div className="text-slate-300">RSS: {h.rss}, StdDev: {h.stddev}, Noise: {h.noise} | {h.method}</div>
              <div className={`px-2 py-1 rounded ${h.classification === 'jamming' ? 'bg-rose-500/20 text-rose-300' : 'bg-emerald-500/20 text-emerald-300'}`}>{h.classLabel} ({h.confidence}%)</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export default RfClassifierDemo;


