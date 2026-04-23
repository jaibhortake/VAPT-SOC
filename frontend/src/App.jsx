import { useState,useEffect } from 'react';
import { wifiAPI, droneAPI } from './Services/Operations/apis.jsx';
import CyAttack from './component/cy_attack';
import { RefreshCw , Shield, Wifi, Zap, Eye, ChevronLeft, Radar, Lock, Unlock, AlertTriangle } from 'lucide-react';
import HackrfControlPanel from './component/hackrf_control_panel'; 
import MacToVendor from './component/mactovendor';
import DroneXtractPanel from './component/drone_xtract';
import RfClassifierDemo from './component/rf_classifier_demo.jsx';
import DroneDetection from './component/drone_detection';
import { useLocation, useNavigate } from 'react-router-dom';

// Using centralized Services/Operations APIs


function App() {
  const [networks, setNetworks] = useState([]);
  const [loading, setLoading] = useState(false);
  const [scanned, setScanned] = useState(false);
  const [selectedNetwork, setSelectedNetwork] = useState(null);
  const [showMacToVendor, setShowMacToVendor] = useState(false);
  const [ouiVendors, setOuiVendors] = useState({});
  const location = useLocation();
  const navigate = useNavigate();

 useEffect(() => {
    if (networks.length === 0) return;
    // Get unique OUIs
    const ouis = Array.from(new Set(
      networks
        .map(n => n.BSSID)
        .filter(Boolean)
        .map(bssid => bssid.toUpperCase().slice(0, 8).replace(/:/g, '-'))
    ));
    // Only fetch for OUIs not already in map
    const ouisToFetch = ouis.filter(oui => !(oui in ouiVendors));
    if (ouisToFetch.length === 0) return;

    // Fetch all vendors in parallel via service
    Promise.all(
      ouisToFetch.map(oui =>
        wifiAPI.macVendor(oui)
          .then(data => [oui, data.vendor || null])
          .catch(() => [oui, null])
      )
    ).then(results => {
      const newMap = { ...ouiVendors };
      results.forEach(([oui, vendor]) => {
        newMap[oui] = vendor;
      });
      setOuiVendors(newMap);
    });
    // eslint-disable-next-line
  }, [networks]);

  const handleScan = () => {
    setLoading(true);
    wifiAPI.scan()
      .then(res => {
        setNetworks(res);
        setLoading(false);
        setScanned(true);
      })
      .catch(() => {
        setLoading(false);
        setScanned(true);
      });
  };

  const handleNetworkClick = (network) => {
    setSelectedNetwork(network);
  };

  const handleBack = () => {
    setSelectedNetwork(null);
    setShowMacToVendor(false);
    navigate('/');
  };


   
//   const startRx = async () => {
//   const response = await fetch("http://localhost:5000/hackrf-start-rx", {
//     method: "POST",
//     headers: {
//       "Content-Type": "application/json"
//     },
//     body: JSON.stringify({ frequency: 1800e6 })
//   });
//   const data = await response.json();
//   console.log(data);
// };
   
//   const startLiveRx = () => {
//   const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
//   const ws = new WebSocket("ws://localhost:6789");
//   ws.binaryType = "arraybuffer";

//   ws.onmessage = (event) => {
//     const buffer = new Int16Array(event.data);
//     const floatBuffer = buffer.map(i => i / 32767);
//     const audioBuffer = audioCtx.createBuffer(1, floatBuffer.length, 48000);
//     audioBuffer.copyToChannel(floatBuffer, 0);

//     const source = audioCtx.createBufferSource();
//     source.buffer = audioBuffer;
//     source.connect(audioCtx.destination);
//     source.start();
//   };
// };


  // Layout styles
 {
   const layoutStyles = {
    display: 'flex',
    width: '1850px',
    height: '100vh',
    margin: '0 auto',
    background: '#f0f4f8'
  };

  const appPanel = {
    width: '664px',
    minWidth: '664px',
    maxWidth: '664px',
    height: '100vh',
    overflowY: 'auto',
    background: '#f0f4f8',
    borderRight: '2px solid #e0e0e0',
    padding: '2rem',
    boxSizing: 'border-box'
  };

  const cyPanel = {
    width: '1186px',
    minWidth: '1186px',
    maxWidth: '1186px',
    height: '100vh',
    overflowY: 'auto',
    background: '#fff',
    padding: '2rem',
    boxSizing: 'border-box'
  };

  const styles = {
    title: {
      fontSize: '2rem',
      marginBottom: '1rem',
      color: '#333',
    },
    list: {
      listStyleType: 'none',
      padding: 0,
      maxWidth: '600px',
      margin: '0 auto',
    },
    listItem: {
      backgroundColor: '#fff',
      padding: '1rem',
      marginBottom: '1rem',
      borderRadius: '8px',
      boxShadow: '0 2px 4px rgba(0,0,0,0.1)',
      textAlign: 'left',
      cursor: 'pointer',
      transition: 'background-color 0.3s',
    },
    scanBtn: {
      padding: '0.8em 2em',
      fontSize: '1.1em',
      borderRadius: '8px',
      border: 'none',
      background: '#646cff',
      color: '#fff',
      cursor: 'pointer',
      marginBottom: '2rem',
    }
  };
 }
    // Show HackRF Control Panel as a full page
  if (location.pathname === '/hackrf') {
    return (
      <div className="min-h-screen w-full flex items-center justify-center bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900">
        <HackrfControlPanel onBack={() => navigate('/')} />
      </div>
    );
  }
  if (location.pathname === '/rf-demo') {
    return (
      <div className="min-h-screen w-full flex items-center justify-center bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900">
        <RfClassifierDemo onBack={() => navigate('/')} />
      </div>
    );
  }
  // Show DroneXtract Panel as a full page
  if (location.pathname === '/drone') {
    return (
      <div className="min-h-screen w-full flex items-center justify-center bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900">
        <DroneXtractPanel onBack={() => navigate('/')} />
      </div>
    );
  }
  // Show Drone Detection Page
  if (location.pathname === '/drone-detection') {
    return (
      <DroneDetection onBack={() => navigate('/')} />
    );
  }
  // Show MAC to Vendor Lookup as a full page
  
  // if (showMacToVendor) {
  //   return (
  //     <div className="min-h-screen w-full flex items-center justify-center bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900">
  //       <MacToVendor onBack={() => setShowMacToVendor(false)} />
  //     </div>
  //   );
  // }

// Only App panel (centered) if no network selected
if (!selectedNetwork) {
  return (
    <div
      className="min-h-screen w-full flex items-center justify-center bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900 relative overflow-hidden"
    >
      <div className="w-[836px] h-[836px] bg-gray-900/50 rounded-2xl shadow-2xl flex flex-col justify-center p-8 relative">
        {/* Animated Background Elements */}
        <div className="absolute inset-0">
          <div className="absolute top-20 left-20 w-72 h-72 bg-blue-500 rounded-full mix-blend-multiply filter blur-xl opacity-20 animate-pulse"></div>
          <div className="absolute top-40 right-20 w-72 h-72 bg-purple-500 rounded-full mix-blend-multiply filter blur-xl opacity-20 animate-pulse delay-1000"></div>
          <div className="absolute -bottom-8 left-20 w-72 h-72 bg-pink-500 rounded-full mix-blend-multiply filter blur-xl opacity-20 animate-pulse delay-2000"></div>
        </div>

        {/* Grid Pattern Overlay */}
        <div className="absolute inset-0 bg-[url('data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iNDAiIGhlaWdodD0iNDAiIHZpZXdCb3g9IjAgMCA0MCA0MCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48ZGVmcz48cGF0dGVybiBpZD0iZ3JpZCIgd2lkdGg9IjQwIiBoZWlnaHQ9IjQwIiBwYXR0ZXJuVW5pdHM9InVzZXJTcGFjZU9uVXNlIj48cGF0aCBkPSJNIDQwIDAgTCAwIDAgMCA0MCIgZmlsbD0ibm9uZSIgc3Ryb2tlPSJyZ2JhKDI1NSwgMjU1LCAyNTUsIDAuMDUpIiBzdHJva2Utd2lkdGg9IjEiLz48L3BhdHRlcm4+PC9kZWZzPjxyZWN0IHdpZHRoPSIxMDAlIiBoZWlnaHQ9IjEwMCUiIGZpbGw9InVybCgjZ3JpZCkiLz48L3N2Zz4=')] opacity-30"></div>

        <div className="relative z-10 flex flex-row items-center justify-center min-h-screen p-8">
          <div className="max-w-4xl w-full">
            {/* Header */}
            <div className="text-center mb-12">
              <div className="flex items-center justify-center mb-6">
                <div className="relative">
                  <Shield className="w-16 h-16 text-cyan-400 animate-pulse" />
                  <div className="absolute -top-2 -right-2 w-6 h-6 bg-green-500 rounded-full animate-ping"></div>
                </div>
                <div className="ml-4 text-left">
                  <h1 className="text-4xl font-bold bg-gradient-to-r from-cyan-400 to-purple-400 bg-clip-text text-transparent">
                    VJTI COE CNDS
                  </h1>
                  <p className="text-gray-300 text-lg">Cybersecurity Network Defense System</p>
                </div>
              </div>
              <div className="flex items-center justify-center space-x-2 text-amber-400 mb-4">
                <Radar className="w-5 h-5 animate-spin" />
                <span className="text-sm font-medium">DRONE NETWORK RECONNAISSANCE</span>
                <Radar className="w-5 h-5 animate-spin" />
              </div>
            </div>

            {/* Main Panel */}
            <div className="bg-gray-900/50 backdrop-blur-xl border border-gray-700/50 rounded-2xl p-8 shadow-2xl">
              <div className="text-center mb-8">
                <h2 className="text-3xl font-bold text-white mb-2">WiFi Network Scanner</h2>
                <p className="text-gray-400">Advanced network discovery and penetration testing platform</p>
              </div>

              {/* Scan Button */}
              <div className="flex justify-center mb-8">
                <button
                  onClick={handleScan}
                  disabled={loading}
                  className={`group relative px-8 py-4 bg-gradient-to-r from-cyan-500 to-blue-600 text-white font-semibold rounded-xl shadow-lg transform transition-all duration-300 hover:scale-105 hover:shadow-cyan-500/25 disabled:opacity-50 disabled:cursor-not-allowed ${loading ? 'animate-pulse' : 'hover:shadow-2xl'}`}
                >
                  <div className="flex items-center space-x-3">
                    {loading ? (
                      <>
                        <Radar className="w-5 h-5 animate-spin" />
                        <span>Scanning Networks...</span>
                      </>
                    ) : (
                      <>
                        <Wifi className="w-5 h-5" />
                        <span>Initiate Network Scan</span>
                      </>
                    )}
                  </div>
                  {!loading && (
                    <div className="absolute inset-0 rounded-xl bg-gradient-to-r from-cyan-400 to-blue-500 opacity-0 group-hover:opacity-20 transition-opacity duration-300"></div>
                  )}
                </button>

              </div>

              {/* Loading Animation */}
              {loading && (
                <div className="text-center py-8">
                  <div className="inline-flex items-center space-x-2">
                    <div className="w-3 h-3 bg-cyan-400 rounded-full animate-bounce"></div>
                    <div className="w-3 h-3 bg-cyan-400 rounded-full animate-bounce delay-100"></div>
                    <div className="w-3 h-3 bg-cyan-400 rounded-full animate-bounce delay-200"></div>
                  </div>
                  <p className="text-cyan-400 mt-4 font-medium">Scanning wireless networks...</p>
                </div>
              )}

              {/* Networks List */}
              {scanned && !loading && (
                <div className="space-y-4">
                  <div className="flex items-center justify-between mb-6">
                    <h3 className="text-xl font-semibold text-white">Discovered Networks</h3>
                    <span className="px-3 py-1 bg-green-500/20 text-green-400 rounded-full text-sm font-medium">
                      {networks.length} Networks Found
                    </span>
                  </div>
                  {networks.length === 0 ? (
                    <div className="text-center py-8">
                      <AlertTriangle className="w-12 h-12 text-amber-400 mx-auto mb-4" />
                      <p className="text-gray-400">No networks detected in range</p>
                    </div>
                  ) : (
                    // Add a fixed height and overflow-y-auto here
                    <div className="grid gap-4 overflow-y-auto" style={{ maxHeight: '340px' }}>
                      {networks.map((net, i) => (
                        <div
                          key={i}
                          onClick={() => handleNetworkClick(net)}
                          className="group relative bg-gray-800/50 backdrop-blur-sm border border-gray-700/50 rounded-xl p-6 cursor-pointer transition-all duration-300 hover:border-cyan-500/50 hover:bg-gray-800/70 hover:shadow-lg hover:shadow-cyan-500/10 transform hover:-translate-y-1"
                        >
                          {/* ...network item content... */}
                          <div className="flex items-center justify-between">
                            <div className="flex items-center space-x-4">
                              <div className="relative">
                                {net.SECURITY.includes('WPA') ? (
                                  <Lock className="w-6 h-6 text-red-400" />
                                ) : (
                                  <Unlock className="w-6 h-6 text-green-400" />
                                )}
                                <div className="absolute -top-1 -right-1 w-3 h-3 bg-cyan-400 rounded-full animate-pulse"></div>
                              </div>
                              <div>
                                <h4 className="text-lg font-semibold text-white group-hover:text-cyan-400 transition-colors">
                                  {net.SSID ? net.SSID.trim() : 'Hidden SSID'}
                                </h4>
                                <p className="text-gray-400 text-sm">BSSID: {net.BSSID}</p>
                              </div>
                            </div>
                            <div className="text-right">
                              <div className="flex items-center space-x-2 mb-1">
                                <span className="text-sm text-gray-400">Signal:</span>
                                <span className="text-cyan-400 font-medium">{net.SIGNAL}</span>
                              </div>
                              <div className="flex items-center space-x-4 text-xs text-gray-500">
                                <span>Ch: {net.CHAN}</span>
                                <span>{net.FREQ}</span>
                                <span className="px-2 py-1 bg-purple-500/20 text-purple-400 rounded">
                                  {net.SECURITY}
                                </span>
                              </div>
                            </div>
                          </div>
                          <div className="absolute inset-0 rounded-xl bg-gradient-to-r from-cyan-500/10 to-purple-500/10 opacity-0 group-hover:opacity-100 transition-opacity duration-300"></div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* HackRF Control Panel Button and Conditional Rendering */}
             <div className="flex justify-center mt-8">
              <button
                className="mb-4 px-6 py-2 bg-cyan-600 text-white rounded-lg shadow hover:bg-cyan-700 transition"
                onClick={() => navigate('/hackrf')}
              >
                Show HackRF Control Panel
              </button>
             </div>
               {/* DroneXtract Panel Button and Conditional Rendering */}
             <div className="flex justify-center mt-8">
                <button
                  className="mb-4 px-6 py-2 bg-blue-600 text-white rounded-lg shadow hover:bg-blue-700 transition"
                  onClick={() => navigate('/drone')}
                >
                  Show DroneXtract Panel
                </button>
              </div>
              {/* Drone Detection Button */}
              <div className="flex justify-center mt-4">
                <button
                  className="px-6 py-2 bg-emerald-600 text-white rounded-lg shadow hover:bg-emerald-700 transition"
                  onClick={() => navigate('/drone-detection')}
                >
                  Start Drone Detection
                </button>
              </div>
              
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

// Both panels side by side
// Attack Panel Component
  return (
  <div className="min-h-screen w-full flex bg-gradient-to-br from-slate-900 via-red-900 to-slate-900 relative overflow-hidden"
    >

      {/* Animated Background */}
      <div className="absolute inset-0">
        <div className="absolute top-20 left-20 w-72 h-72 bg-red-500 rounded-full mix-blend-multiply filter blur-xl opacity-20 animate-pulse"></div>
        <div className="absolute top-40 right-20 w-72 h-72 bg-orange-500 rounded-full mix-blend-multiply filter blur-xl opacity-20 animate-pulse delay-1000"></div>
        <div className="absolute -bottom-8 left-20 w-72 h-72 bg-pink-500 rounded-full mix-blend-multiply filter blur-xl opacity-20 animate-pulse delay-2000"></div>
      </div>

      <div className="relative z-10 flex w-full h-full">
        {/* Left Panel - Network List */}
     <div
      className="bg-gray-900/30 backdrop-blur-xl border-r border-gray-700/50 p-6 flex flex-col"
      style={{ width: '580px', height: '1282px' }}
    >
      <div className="mb-6">
        <div className="flex items-center space-x-3 mb-4">
          <Shield className="w-8 h-8 text-cyan-400" />
          <h2 className="text-xl font-bold text-white">VJTI COE CNDS</h2>
        </div>
        <div className="flex flex-row items-center justify-between mb-4">
           <button
          onClick={handleScan}
          disabled={loading}
          className="w-1/2 px-4 py-3 bg-gradient-to-r from-cyan-500 to-blue-600 text-white font-semibold rounded-lg shadow-lg transition-all duration-300 hover:shadow-cyan-500/25 disabled:opacity-50 "
        >
          {loading ? 'Scanning...' : 'Network Scan'}
        </button>

          {/* Toggle MAC-to-Vendor Panel Button */}
        <button
          onClick={() => setShowMacToVendor((prev) => !prev)}
          className="w-10 h-10 mt-4 flex items-center justify-center bg-gradient-to-r from-purple-500 to-pink-600 text-white rounded-full shadow-lg transition-all duration-300 hover:shadow-pink-500/25"
          title={showMacToVendor ? 'Show Attack Panel' : 'MAC to Vendor Lookup'}
        >
          <RefreshCw className="w-6 h-6" />
        </button>
        </div>
      </div>

      {scanned && !loading && (
    <div className="flex-1 overflow-y-auto space-y-3">
      {networks.map((net, i) => {
      const oui = net.BSSID ? net.BSSID.toUpperCase().slice(0, 8).replace(/:/g, '-') : '';
      const vendor = ouiVendors[oui];
      const isKnown = vendor && vendor !== "Vendor not found";
      return (
        <div
          key={i}
          onClick={() => handleNetworkClick(net)}
          className={`p-4 rounded-lg cursor-pointer transition-all duration-300 border
            ${selectedNetwork?.BSSID === net.BSSID 
              ? 'bg-cyan-500/20 border-cyan-500/50' 
              : isKnown 
                ? 'bg-blue-800/30 border-blue-400' 
                : 'bg-red-800/30 border-red-400'
            }`}
        >
          <h4 className="text-white font-medium">SSID : {net.SSID || 'Hidden SSID'}</h4>
          <p className="text-gray-400 text-sm">Signal : {net.SIGNAL} | Channel no.: {net.CHAN}</p>
          <p className={`text-xs mt-1 ${isKnown ? 'text-blue-300' : 'text-red-300'}`}>
            {isKnown ? `Vendor: ${vendor}` : 'Vendor not found'}
          </p>
        </div>
      );
   })}
    </div>
  )}
</div>
      
        {!showMacToVendor ? (
          // Right Panel - Attack Interface
          <div className="flex-1 p-8 overflow-y-auto" style={{ minWidth: '1215px', height: '1282px' }}>
            <CyAttack network={selectedNetwork} onBack={handleBack} />
          </div>
        ) : (
          // Right panel - mac to vendor lookup
          <div className="flex-1 p-8 overflow-y-auto" style={{ minWidth: '1215px', height: '1282px' }}>
            <MacToVendor network={selectedNetwork} onBack={handleBack} />
          </div>
        )}
        

      </div>
    </div>
  );
}

export default App;
