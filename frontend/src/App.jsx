import { useState, useEffect } from 'react';
import { Routes, Route, useNavigate } from 'react-router-dom';
import { wifiAPI } from './Services/Operations/apis.jsx';
import {
  RefreshCw,
  Shield,
  Wifi,
  Radar,
  Lock,
  Unlock,
  AlertTriangle,
} from 'lucide-react';

import Sidebar from './component/Sidebar.jsx';
import CyAttack from './component/cy_attack';
import HackrfControlPanel from './component/hackrf_control_panel';
import MacToVendor from './component/mactovendor';
import DroneXtractPanel from './component/drone_xtract';
import RfClassifierDemo from './component/rf_classifier_demo.jsx';
import DroneDetection from './component/drone_detection';
import MapLocation from './component/maplocation.jsx';


// ─── WiFi Scanner page ───────────────────────────────────────────────────────

function WifiScanner() {
  const [networks, setNetworks] = useState([]);
  const [loading, setLoading] = useState(false);
  const [scanned, setScanned] = useState(false);
  const [selectedNetwork, setSelectedNetwork] = useState(null);
  const [showMacToVendor, setShowMacToVendor] = useState(false);
  const [ouiVendors, setOuiVendors] = useState({});
  const navigate = useNavigate();

  useEffect(() => {
    if (networks.length === 0) return;
    const ouis = Array.from(
      new Set(
        networks
          .map((n) => n.BSSID)
          .filter(Boolean)
          .map((bssid) => bssid.toUpperCase().slice(0, 8).replace(/:/g, '-'))
      )
    );
    const ouisToFetch = ouis.filter((oui) => !(oui in ouiVendors));
    if (!ouisToFetch.length) return;
    Promise.all(
      ouisToFetch.map((oui) =>
        wifiAPI
          .macVendor(oui)
          .then((data) => [oui, data.vendor || null])
          .catch(() => [oui, null])
      )
    ).then((results) => {
      const newMap = { ...ouiVendors };
      results.forEach(([oui, vendor]) => {
        newMap[oui] = vendor;
      });
      setOuiVendors(newMap);
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [networks]);

  const handleScan = () => {
    setLoading(true);
    wifiAPI
      .scan()
      .then((res) => {
        setNetworks(Array.isArray(res) ? res : []);
        setLoading(false);
        setScanned(true);
      })
      .catch(() => {
        setLoading(false);
        setScanned(true);
      });
  };

  const handleBack = () => {
    setSelectedNetwork(null);
    setShowMacToVendor(false);
  };

  // ── Attack / MAC-lookup split view ──
  if (selectedNetwork) {
    return (
      <div className="flex w-full h-full bg-gradient-to-br from-slate-900 via-red-900 to-slate-900 relative overflow-hidden">
        <div className="absolute inset-0 pointer-events-none">
          <div className="absolute top-20 left-20 w-72 h-72 bg-red-500 rounded-full mix-blend-multiply filter blur-xl opacity-20 animate-pulse" />
          <div className="absolute top-40 right-20 w-72 h-72 bg-orange-500 rounded-full mix-blend-multiply filter blur-xl opacity-20 animate-pulse delay-1000" />
        </div>

        <div className="relative z-10 flex w-full h-full">
          {/* Left — network list */}
          <div className="bg-gray-900/30 backdrop-blur-xl border-r border-gray-700/50 p-6 flex flex-col w-72 shrink-0 overflow-y-auto">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-white font-bold text-lg">Networks</h2>
              <div className="flex gap-2">
                <button
                  onClick={handleScan}
                  disabled={loading}
                  className="px-3 py-1.5 bg-cyan-600 hover:bg-cyan-700 text-white text-sm rounded-lg disabled:opacity-50"
                >
                  {loading ? 'Scanning…' : 'Rescan'}
                </button>
                <button
                  onClick={() => setShowMacToVendor((p) => !p)}
                  className="p-1.5 bg-purple-600 hover:bg-purple-700 rounded-lg"
                  title={showMacToVendor ? 'Show Attack Panel' : 'MAC Lookup'}
                >
                  <RefreshCw className="w-4 h-4 text-white" />
                </button>
              </div>
            </div>

            <div className="flex-1 space-y-2">
              {networks.map((net, i) => {
                const oui = net.BSSID
                  ? net.BSSID.toUpperCase().slice(0, 8).replace(/:/g, '-')
                  : '';
                const vendor = ouiVendors[oui];
                const isKnown = vendor && vendor !== 'Vendor not found';
                return (
                  <div
                    key={i}
                    onClick={() => setSelectedNetwork(net)}
                    className={`p-3 rounded-lg cursor-pointer border transition-all duration-200
                      ${
                        selectedNetwork?.BSSID === net.BSSID
                          ? 'bg-cyan-500/20 border-cyan-500/50'
                          : isKnown
                          ? 'bg-blue-800/30 border-blue-400/40'
                          : 'bg-red-800/30 border-red-400/40'
                      }`}
                  >
                    <p className="text-white text-sm font-medium truncate">
                      {net.SSID || 'Hidden SSID'}
                    </p>
                    <p className="text-gray-400 text-xs">
                      {net.SIGNAL}% · Ch {net.CHAN}
                    </p>
                    {isKnown && (
                      <p className="text-blue-300 text-xs truncate">{vendor}</p>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          {/* Right — attack or MAC panel */}
          <div className="flex-1 p-6 overflow-y-auto">
            {showMacToVendor ? (
              <MacToVendor network={selectedNetwork} onBack={handleBack} />
            ) : (
              <CyAttack network={selectedNetwork} onBack={handleBack} />
            )}
          </div>
        </div>
      </div>
    );
  }

  // ── Default: scanner dashboard ──
  return (
    <div className="flex flex-col h-full p-8 bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900">
      {/* Header */}
      <div className="text-center mb-10">
        <div className="flex items-center justify-center gap-4 mb-3">
          <div className="relative">
            <Shield className="w-14 h-14 text-cyan-400 animate-pulse" />
            <span className="absolute -top-1 -right-1 w-5 h-5 bg-green-500 rounded-full animate-ping" />
          </div>
          <div className="text-left">
            <h1 className="text-4xl font-bold bg-gradient-to-r from-cyan-400 to-purple-400 bg-clip-text text-transparent">
              VJTI COE CNDS
            </h1>
            <p className="text-gray-300">Cybersecurity Network Defense System</p>
          </div>
        </div>
        <div className="flex items-center justify-center gap-2 text-amber-400">
          <Radar className="w-4 h-4 animate-spin" />
          <span className="text-sm font-medium">DRONE NETWORK RECONNAISSANCE</span>
          <Radar className="w-4 h-4 animate-spin" />
        </div>
      </div>

      {/* Scanner card */}
      <div className="max-w-3xl mx-auto w-full bg-gray-900/50 backdrop-blur-xl border border-gray-700/50 rounded-2xl p-8 shadow-2xl">
        <h2 className="text-2xl font-bold text-white text-center mb-2">
          WiFi Network Scanner
        </h2>
        <p className="text-gray-400 text-center mb-6 text-sm">
          Advanced network discovery and penetration testing platform
        </p>

        {/* Scan button */}
        <div className="flex justify-center mb-6">
          <button
            onClick={handleScan}
            disabled={loading}
            className="group relative px-8 py-3 bg-gradient-to-r from-cyan-500 to-blue-600 text-white font-semibold rounded-xl shadow-lg transform transition-all duration-300 hover:scale-105 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <div className="flex items-center gap-3">
              {loading ? (
                <>
                  <Radar className="w-5 h-5 animate-spin" />
                  <span>Scanning Networks…</span>
                </>
              ) : (
                <>
                  <Wifi className="w-5 h-5" />
                  <span>Initiate Network Scan</span>
                </>
              )}
            </div>
          </button>
        </div>

        {/* Loading dots */}
        {loading && (
          <div className="text-center py-6">
            <div className="inline-flex gap-2">
              {[0, 1, 2].map((i) => (
                <div
                  key={i}
                  className="w-3 h-3 bg-cyan-400 rounded-full animate-bounce"
                  style={{ animationDelay: `${i * 100}ms` }}
                />
              ))}
            </div>
            <p className="text-cyan-400 mt-3 text-sm">Scanning wireless networks…</p>
          </div>
        )}

        {/* Results */}
        {scanned && !loading && (
          <div>
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold text-white">Discovered Networks</h3>
              <span className="px-3 py-1 bg-green-500/20 text-green-400 rounded-full text-xs font-medium">
                {networks.length} Found
              </span>
            </div>
            {networks.length === 0 ? (
              <div className="text-center py-8">
                <AlertTriangle className="w-10 h-10 text-amber-400 mx-auto mb-3" />
                <p className="text-gray-400 text-sm">No networks detected in range</p>
              </div>
            ) : (
              <div className="space-y-3 max-h-72 overflow-y-auto pr-1">
                {networks.map((net, i) => (
                  <div
                    key={i}
                    onClick={() => setSelectedNetwork(net)}
                    className="group bg-gray-800/50 border border-gray-700/50 rounded-xl p-4 cursor-pointer hover:border-cyan-500/50 hover:bg-gray-800/70 hover:shadow-lg hover:shadow-cyan-500/10 transition-all duration-200 hover:-translate-y-0.5"
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <div className="relative">
                          {net.SECURITY?.includes('WPA') ? (
                            <Lock className="w-5 h-5 text-red-400" />
                          ) : (
                            <Unlock className="w-5 h-5 text-green-400" />
                          )}
                          <span className="absolute -top-0.5 -right-0.5 w-2.5 h-2.5 bg-cyan-400 rounded-full animate-pulse" />
                        </div>
                        <div>
                          <p className="text-white font-medium group-hover:text-cyan-400 transition-colors">
                            {net.SSID?.trim() || 'Hidden SSID'}
                          </p>
                          <p className="text-gray-500 text-xs">{net.BSSID}</p>
                        </div>
                      </div>
                      <div className="text-right text-xs text-gray-400">
                        <p>Signal: <span className="text-cyan-400">{net.SIGNAL}</span></p>
                        <p>Ch {net.CHAN} · {net.FREQ} MHz</p>
                        <span className="px-2 py-0.5 bg-purple-500/20 text-purple-300 rounded">
                          {net.SECURITY}
                        </span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}


// ─── Root layout with persistent sidebar ─────────────────────────────────────

function Layout() {
  return (
    <div className="flex min-h-screen bg-gray-950">
      <Sidebar />
      <main className="flex-1 overflow-auto">
        <Routes>
          <Route path="/" element={<WifiScanner />} />
          <Route path="/hackrf" element={<HackrfControlPanel />} />
          <Route path="/drone" element={<DroneXtractPanel />} />
          <Route path="/drone-detection" element={<DroneDetection />} />
          <Route path="/rf-demo" element={<RfClassifierDemo />} />
          <Route path="/map" element={<MapLocation />} />
          <Route path="/mac-lookup" element={<MacToVendor />} />
        </Routes>
      </main>
    </div>
  );
}

export default Layout;
