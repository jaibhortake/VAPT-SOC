import React, { useRef, useState, useEffect } from "react";
import axios from "axios";
const BASE_URL = "http://localhost:5000";
const telemetryIndicators = [
  "Height Above Takeoff (feet)",
  "Height Above Ground at Drone Location (feet)",
  "Ground Elevation at Drone Location (feet)",
  "Ground Elevation at Drone Location (feet)",
  "Altitude Above Sea Level (feet)",
  "Height Sonar (feet)",
  "Speed (mph)",
  "Distance (feet)",
  "Mileage (feet)",
  "Satellites",
  "GPS Level",
  "Voltage (V)",
  "Max Altitude (feet)",
  "Max Ascent (feet)",
  "Max Speed (mph)",
  "Max Distance (feet)",
  "X Speed (mph)",
  "Y Speed (mph)",
  "Z Speed (mph)",
  "Compass Heading (degrees)",
  "Pitch (degrees)",
  "Roll (degrees)",
  "RC Elevator",
  "RC Aileron",
  "RC Throttle",
  "RC Rudder",
  "RC Elevator (percent)",
  "RC Aileron (percent)",
  "RC Throttle (percent)",
  "RC Rudder (percent)",
  "Gimbal Heading (degrees)",
  "Gimbal Pitch (degrees)",
  "Gimbal Roll (degrees)",
  "Battery Percent",
  "Voltage Cell 1",
  "Voltage Cell 2",
  "Voltage Cell 3",
  "Voltage Cell 4",
  "Voltage Cell 5",
  "Voltage Cell 6",
  "Current (A)",
  "Battery Temperature (F)",
  "Altitude (feet)",
  "Ascent (feet)",
  "Flyc State Raw",
  "Back to Main Menu",
  "Exit DroneXtract"
];

function DroneXtractPanel({ onBack }) {
  const parseInputRef = useRef(null);
  const analyzeInputRef = useRef(null);
  const [parseHistory, setParseHistory] = useState([]);
  const [analyzeHistory, setAnalyzeHistory] = useState([]);
  const [pathAnalysisHistory, setPathAnalysisHistory] = useState([]);
  const [telemetryVisHistory, setTelemetryVisHistory] = useState([]);
  const [selectedOutput, setSelectedOutput] = useState('');
  const [selectedFile, setSelectedFile] = useState('');

  // Telemetry Mapping states
  const [showTelemetry, setShowTelemetry] = useState(false);
  const [telemetryMode, setTelemetryMode] = useState(""); // "flight_map" or "visualization"
  const [selectedTelemetryFile, setSelectedTelemetryFile] = useState(null);
  const [selectedIndicator, setSelectedIndicator] = useState(telemetryIndicators[0]);
  const telemetryInputRef = useRef(null);

  useEffect(() => {
    axios.get(`${BASE_URL}/drone/parse/history`).then(res => setParseHistory(res.data.files));
    axios.get(`${BASE_URL}/drone/analyze/history`).then(res => setAnalyzeHistory(res.data.files));
    axios.get(`${BASE_URL}/drone/path_analysis/history`).then(res => setPathAnalysisHistory(res.data.files));
    axios.get(`${BASE_URL}/drone/telemetry_visualization/history`).then(res => setTelemetryVisHistory(res.data.files));
  }, []);

  const refreshHistories = () => {
    axios.get(`${BASE_URL}/drone/parse/history`).then(res => setParseHistory(res.data.files));
    axios.get(`${BASE_URL}/drone/analyze/history`).then(res => setAnalyzeHistory(res.data.files));
    axios.get(`${BASE_URL}/drone/path_analysis/history`).then(res => setPathAnalysisHistory(res.data.files));
    axios.get(`${BASE_URL}/drone/telemetry_visualization/history`).then(res => setTelemetryVisHistory(res.data.files));
  };

  // Handler for Upload & Parse
  const handleDroneFileParse = async (e) => {
    const file = e.target.files[0];
    if (!file) return alert("❌ No file selected");

    const formData = new FormData();
    formData.append("file", file);

    try {
      // STEP 1: Upload
      const uploadRes = await axios.post(`${BASE_URL}/drone/upload`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      alert(`✅ Uploaded: ${uploadRes.data.path}`);

      // STEP 2: Parse
      const parseRes = await axios.post(`${BASE_URL}/drone/parse`, {
        path: uploadRes.data.path,
      });
      alert(`🧩 Parse complete!\nParsed file: ${parseRes.data.output}`);
      refreshHistories();
    } catch (err) {
      if (err.response) {
        alert("❌ Parse failed: " + err.response.data.error);
      } else {
        alert("❌ Upload or parse failed");
      }
    }
  };

  // Handler for Analyze
  const handleDroneFileAnalyze = async (e) => {
    const file = e.target.files[0];
    if (!file) return alert("❌ No file selected");

    const formData = new FormData();
    formData.append("file", file);

    try {
      // STEP 1: Upload
      const uploadRes = await axios.post(`${BASE_URL}/drone/upload`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      alert(`✅ Uploaded: ${uploadRes.data.path}`);

      // STEP 2: Analyze
      const analyzeRes = await axios.post('http://localhost:5000/drone/analyze', {
        path: uploadRes.data.path,
      });
      alert(`📊 Analysis complete!\nReport file: ${analyzeRes.data.report}`);
      refreshHistories();
    } catch (err) {
      if (err.response) {
        alert("❌ Analyze failed: " + err.response.data.error);
      } else {
        alert("❌ Upload or analyze failed");
      }
    }
  };

  // Handler for Telemetry Mapping file upload (for visualization)
  const handleTelemetryFile = (e) => {
    const file = e.target.files[0];
    if (!file) return alert("❌ No file selected");
    setSelectedTelemetryFile(file);
  };

  // Handler for Telemetry Mapping submit (for visualization)
  const handleTelemetrySubmit = async () => {
      if (!selectedTelemetryFile) return alert("❌ No file selected");
      if (!telemetryMode) return alert("❌ Select a telemetry mode");

      // Upload file first
      const formData = new FormData();
      formData.append("file", selectedTelemetryFile);

      try {
        const uploadRes = await axios.post('http://localhost:5000/drone/upload', formData, {
          headers: { 'Content-Type': 'multipart/form-data' }
        });

        // Prepare payload
        let payload = {
          path: uploadRes.data.path,
          mode: telemetryMode
        };
        if (telemetryMode === "visualization") {
          payload.indicator_name = selectedIndicator;
        }

        // Call backend
        const telemRes = await axios.post(`${BASE_URL}/drone/telemetry`, payload);
        if (telemRes.data.status === "flight_map_generated") {
          alert("🗺️ Flight Path Map generated!\nFile: " + telemRes.data.output);
          const filename = telemRes.data.output.split('/').pop().split('\\').pop();
          handleShowOutput('path_analysis', filename);
        } else if (telemRes.data.status === "visualization_generated" || telemRes.data.status === "ok") {
          alert("📊 Visualization generated!\nFile: " + telemRes.data.output);
          const filename = telemRes.data.output.split('/').pop().split('\\').pop();
          handleShowOutput('telemetry_visualization', filename);
        } else {
          alert("Unknown response: " + JSON.stringify(telemRes.data));
        }
        setSelectedTelemetryFile(null);
        setTelemetryMode("");
        setShowTelemetry(false);
        refreshHistories();
      } catch (err) {
        alert("❌ Telemetry mapping failed: " + (err.response?.data?.error || err.message));
      }
  };

  // Handler for Flight Path Analysis (direct upload & run)
  const handleFlightPathFile = async (e) => {
    const file = e.target.files[0];
    if (!file) return alert("❌ No file selected");

    const formData = new FormData();
    formData.append("file", file);

    try {
      // Upload
      const uploadRes = await axios.post(`${BASE_URL}/drone/upload`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });

      // Run flight path analysis
      const payload = {
        path: uploadRes.data.path,
        mode: "flight_map"
      };
      const telemRes = await axios.post(`${BASE_URL}/drone/telemetry`, payload);
      console.log(telemRes.data);
      if (telemRes.data.status === "flight_map_generated") {
        alert("🗺️ Flight Path Map generated!\nFile: " + telemRes.data.output);
        const filename = telemRes.data.output.split('/').pop().split('\\').pop();
        handleShowOutput('path_analysis', filename);
      } else {
        alert("Unknown response: " + JSON.stringify(telemRes.data));
      }
      setTelemetryMode("");
      setShowTelemetry(false);
      refreshHistories();
    } catch (err) {
      alert("❌ Flight Path Analysis failed: " + (err.response?.data?.error || err.message));
    }
  };

  const handleShowOutput = async (type, filename) => {
    let url;
    if (type === 'parse') {
      url = `${BASE_URL}/drone/parse/output/${filename}`;
    } else if (type === 'analyze') {
      url = `${BASE_URL}/drone/analyze/output/${filename}`;
    } else if (type === 'path_analysis') {
      url = `${BASE_URL}/drone/path_analysis/output/${filename}`;
    } else if (type === 'telemetry_visualization') {
      url = `${BASE_URL}/drone/telemetry_visualization/output/${filename}`;
    }
    if (filename.endsWith('.png')) {
    // Fetch as blob and show as image
    const res = await fetch(url);
    const blob = await res.blob();
    const imgUrl = URL.createObjectURL(blob);
    setSelectedOutput(<img src={imgUrl} alt={filename} style={{maxWidth: '100%', maxHeight: '600px'}} />);
  } else {
    // Fetch as text
    const res = await fetch(url);
    const text = await res.text();
    setSelectedOutput(<pre className="whitespace-pre-wrap text-white text-sm">{text}</pre>);
  }
   setSelectedFile(filename);
  };

  return (
  <div className="min-h-screen w-full flex bg-gradient-to-br from-slate-900 via-blue-900 to-slate-900">
    {/* Left Panel: Function Buttons */}
    <div className="w-1/5 flex flex-col items-center justify-start pt-16 space-y-6 bg-slate-900/60 border-r border-gray-700/50">
      <h2 className="text-2xl font-bold text-white mb-8">DRONEXTRACT PANEL</h2>
      {/* Upload & Parse */}
      <input
        type="file"
        id="droneFileParseInput"
        accept=".csv,.kml,.gpx"
        ref={parseInputRef}
        onChange={handleDroneFileParse}
        style={{ display: 'none' }}
      />
      <button
        onClick={() => parseInputRef.current.click()}
        className="px-6 py-3 bg-green-600 text-white rounded-lg shadow hover:bg-green-700 transition"
      >
        Upload & Parse Drone File
      </button>
      {/* Upload & Analyze */}
      <input
        type="file"
        id="droneFileAnalyzeInput"
        accept=".csv,.kml,.gpx"
        ref={analyzeInputRef}
        onChange={handleDroneFileAnalyze}
        style={{ display: 'none' }}
      />
      <button
        onClick={() => analyzeInputRef.current.click()}
        className="px-6 py-3 bg-blue-600 text-white rounded-lg shadow hover:bg-blue-700 transition"
      >
        Upload & Analyze Drone File
      </button>
      {/* Telemetry Mapping */}
      <button
        onClick={() => setShowTelemetry(!showTelemetry)}
        className="px-6 py-3 bg-purple-600 text-white rounded-lg shadow hover:bg-purple-700 transition"
      >
        Telemetry Mapping
      </button>
      {showTelemetry && (
        <div className="flex flex-col items-center space-y-2 w-full mt-2">
          {/* Flight Path Analysis */}
          <input
            type="file"
            accept=".csv,.kml,.gpx"
            id="flightPathInput"
            style={{ display: 'none' }}
            onChange={handleFlightPathFile}
          />
          <button
            className="w-4/5 px-4 py-2 rounded bg-gray-200"
            onClick={() => document.getElementById('flightPathInput').click()}
          >
            Flight Path Analysis
          </button>
          {/* Telemetry Visualization */}
          <button
            className={`w-4/5 px-4 py-2 rounded ${telemetryMode === "visualization" ? "bg-purple-800 text-white" : "bg-gray-200"}`}
            onClick={() => setTelemetryMode("visualization")}
          >
            Telemetry Visualization
          </button>
          {telemetryMode === "visualization" && (
            <>
              <input
                type="file"
                accept=".csv,.kml,.gpx"
                ref={telemetryInputRef}
                style={{ display: 'none' }}
                onChange={handleTelemetryFile}
              />
              <button
                className="w-4/5 px-4 py-2 bg-indigo-600 text-white rounded hover:bg-indigo-700"
                onClick={() => telemetryInputRef.current.click()}
              >
                {selectedTelemetryFile ? selectedTelemetryFile.name : "Select File"}
              </button>
              <select
                className="w-4/5 p-2 rounded mt-2"
                value={selectedIndicator}
                onChange={e => setSelectedIndicator(e.target.value)}
              >
                {telemetryIndicators.map((name, idx) => (
                  <option key={idx} value={name}>{`${idx + 1}. ${name}`}</option>
                ))}
              </select>
              <button
                className="w-4/5 px-4 py-2 mt-2 bg-green-700 text-white rounded hover:bg-green-800"
                onClick={handleTelemetrySubmit}
              >
                Run
              </button>
            </>
          )}
        </div>
      )}
      <button
        onClick={onBack}
        className="mt-8 px-6 py-2 bg-gray-700 text-white rounded hover:bg-gray-600 transition"
      >
        Back
      </button>
    </div>

    {/* Middle Panel: Output Viewer */}
    <div className="w-3/5 flex flex-col items-center justify-start pt-16 px-8">
      <h3 className="text-xl font-bold text-white mb-4">{selectedFile ? `Output: ${selectedFile}` : "Select a file from history"}</h3>
      <div className="w-full h-[600px] bg-gray-900 rounded-lg p-4 overflow-y-auto border border-gray-700">
        <div className="w-full h-[600px] bg-gray-900 rounded-lg p-4 overflow-y-auto border border-gray-700">
          {selectedOutput}
        </div>
      </div>
    </div>

    {/* Right Panel: History Dropdowns */}
    <div className="w-1/5 flex flex-col items-center justify-start pt-16 space-y-10 bg-slate-900/60 border-l border-gray-700/50">
      <div className="w-full px-4">
        <h4 className="text-lg font-semibold text-white mb-2">Parse History</h4>
        <select
          className="w-full p-2 rounded"
          onChange={e => handleShowOutput('parse', e.target.value)}
          defaultValue=""
        >
          <option value="">Select file</option>
          {parseHistory.map(f => (
            <option key={f} value={f}>{f}</option>
          ))}
        </select>
      </div>
      <div className="w-full px-4">
        <h4 className="text-lg font-semibold text-white mb-2">Analyze History</h4>
        <select
          className="w-full p-2 rounded"
          onChange={e => handleShowOutput('analyze', e.target.value)}
          defaultValue=""
        >
          <option value="">Select file</option>
          {analyzeHistory.map(f => (
            <option key={f} value={f}>{f}</option>
          ))}
        </select>
      </div>
      <div className="w-full px-4">
        <h4 className="text-lg font-semibold text-white mb-2">Flight Path Analysis History</h4>
        <select
          className="w-full p-2 rounded"
          onChange={e => handleShowOutput('path_analysis', e.target.value)}
          defaultValue=""
        >
          <option value="">Select file</option>
          {pathAnalysisHistory.map(f => (
            <option key={f} value={f}>{f}</option>
          ))}
        </select>
      </div>
      <div className="w-full px-4">
        <h4 className="text-lg font-semibold text-white mb-2">Telemetry Visualization History</h4>
        <select
          className="w-full p-2 rounded"
          onChange={e => handleShowOutput('telemetry_visualization', e.target.value)}
          defaultValue=""
        >
          <option value="">Select file</option>
          {telemetryVisHistory.map(f => (
            <option key={f} value={f}>{f}</option>
          ))}
        </select>
      </div>
    </div>
  </div>
  );
}

export default DroneXtractPanel;
