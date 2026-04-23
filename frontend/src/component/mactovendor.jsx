import React, { useState, useEffect } from "react";
const BASE_URL = "http://localhost:5000";
function MacToVendor({ network, onBack }) {
  const [mac, setMac] = useState("");
  const [vendor, setVendor] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    if (network && network.BSSID) {
      const bssid = network.BSSID.replace(/:/g, "-").toUpperCase();
      setMac(bssid.slice(0, 8));
    }
  }, [network]);

  const handleLookup = async () => {
    setError("");
    setVendor("");
    if (!mac) {
      setError("Please enter a MAC address.");
      return;
    }
    try {
      const res = await fetch(`${BASE_URL}/mac-vendor`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ mac }),
      });
      const data = await res.json();
      if (data.vendor) setVendor(data.vendor);
      else setError(data.error || "Vendor not found");
    } catch (err) {
      setError("Error connecting to backend.");
    }
  };

  return (
    <div className="bg-gray-900/80 rounded-xl p-8 max-w-md mx-auto shadow-lg">
      <h2 className="text-2xl font-bold text-white mb-4">MAC to Vendor Lookup</h2>
      <input
        type="text"
        value={mac}
        onChange={e => setMac(e.target.value)}
        placeholder="e.g. 30-F3-3A"
        className="w-full p-2 rounded mb-4 bg-gray-800 text-white border border-gray-700"
      />
      <button
        onClick={handleLookup}
        className="px-4 py-2 bg-cyan-600 text-white rounded hover:bg-cyan-700 transition"
      >
        Lookup Vendor
      </button>
      {vendor && <div className="mt-4 text-green-400">Vendor: {vendor}</div>}
      {error && <div className="mt-4 text-red-400">{error}</div>}
      <button
        onClick={onBack}
        className="mt-6 px-4 py-2 bg-gray-700 text-white rounded hover:bg-gray-600 transition"
      >
        Back
      </button>
    </div>
  );
}

export default MacToVendor;
