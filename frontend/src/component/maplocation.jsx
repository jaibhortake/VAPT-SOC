import { useState, useEffect } from 'react';
import { MapContainer, TileLayer, Marker, Polyline, Popup, useMap } from 'react-leaflet';
import L from 'leaflet';
import { MapPin, Wifi, AlertTriangle } from 'lucide-react';
import { wifiAPI } from '../Services/Operations/apis.jsx';

const BASE_LAT = 19.020914;
const BASE_LON = 72.855956;

const signalColor = (signal) => {
  if (signal > 70) return 'green';
  if (signal > 40) return 'orange';
  return 'red';
};

const markerIcon = (color) =>
  new L.Icon({
    iconUrl:
      color === 'green'
        ? 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-green.png'
        : color === 'orange'
        ? 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-orange.png'
        : 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-red.png',
    iconSize: [18, 28],
    iconAnchor: [9, 28],
    popupAnchor: [1, -24],
    shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
    shadowSize: [28, 28],
  });

const baseIcon = new L.Icon({
  iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-blue.png',
  iconSize: [22, 34],
  iconAnchor: [11, 34],
  popupAnchor: [1, -30],
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
  shadowSize: [34, 34],
});

// Spread simulated positions around base for APs that have no real GPS
function simulatedPosition(index, total) {
  const angle = (2 * Math.PI * index) / Math.max(total, 1);
  const radius = 0.002 + (index % 3) * 0.001;
  return [
    BASE_LAT + radius * Math.cos(angle),
    BASE_LON + radius * Math.sin(angle),
  ];
}

function RecenterMap({ lat, lon }) {
  const map = useMap();
  useEffect(() => {
    map.setView([lat, lon], map.getZoom());
  }, [lat, lon, map]);
  return null;
}

export default function MapLocation({ networks: propNetworks }) {
  const [networks, setNetworks] = useState(propNetworks || []);
  const [loading, setLoading] = useState(false);
  const [userLocation, setUserLocation] = useState(null);

  // Try to get the user's real GPS location
  useEffect(() => {
    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (pos) => setUserLocation({ lat: pos.coords.latitude, lon: pos.coords.longitude }),
        () => setUserLocation(null)
      );
    }
  }, []);

  const handleScan = () => {
    setLoading(true);
    wifiAPI.scan()
      .then((res) => {
        setNetworks(Array.isArray(res) ? res : []);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  };

  const centerLat = userLocation?.lat ?? BASE_LAT;
  const centerLon = userLocation?.lon ?? BASE_LON;

  return (
    <div className="flex flex-col h-full bg-gray-950">
      {/* Header */}
      <div className="flex items-center justify-between px-6 py-4 border-b border-gray-800">
        <div className="flex items-center gap-3">
          <MapPin className="text-pink-400 w-6 h-6" />
          <div>
            <h1 className="text-white font-bold text-xl">Map View</h1>
            <p className="text-gray-400 text-xs">
              {userLocation ? 'Using your GPS location' : 'Using VJTI base location — allow GPS for your real position'}
            </p>
          </div>
        </div>
        <button
          onClick={handleScan}
          disabled={loading}
          className="flex items-center gap-2 px-4 py-2 bg-cyan-600 hover:bg-cyan-700 text-white rounded-lg text-sm disabled:opacity-50 transition"
        >
          <Wifi className="w-4 h-4" />
          {loading ? 'Scanning…' : 'Scan & Plot Networks'}
        </button>
      </div>

      {/* Info banner when no real GPS for APs */}
      {networks.length > 0 && (
        <div className="flex items-center gap-2 px-6 py-2 bg-amber-900/30 border-b border-amber-700/40 text-amber-300 text-xs">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          WiFi APs don't broadcast GPS. Positions are simulated around your scan location for visualization.
        </div>
      )}

      {/* Map */}
      <div style={{ flex: 1, minHeight: 0, height: 'calc(100vh - 130px)' }}>
        <MapContainer
          center={[centerLat, centerLon]}
          zoom={16}
          style={{ height: '100%', width: '100%' }}
        >
          <RecenterMap lat={centerLat} lon={centerLon} />
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />

          {/* Scan base marker */}
          <Marker position={[centerLat, centerLon]} icon={baseIcon}>
            <Popup>
              <b>Scan Location</b>
              <br />
              {centerLat.toFixed(6)}, {centerLon.toFixed(6)}
            </Popup>
          </Marker>

          {/* Network markers with simulated positions */}
          {networks.map((net, idx) => {
            const [lat, lon] = net.LAT && net.LON
              ? [net.LAT, net.LON]
              : simulatedPosition(idx, networks.length);
            const color = signalColor(net.SIGNAL);
            return (
              <div key={idx}>
                <Polyline
                  positions={[[centerLat, centerLon], [lat, lon]]}
                  pathOptions={{ color, dashArray: '4 8', weight: 2, opacity: 0.6 }}
                />
                <Marker position={[lat, lon]} icon={markerIcon(color)}>
                  <Popup>
                    <b>{net.SSID || 'Hidden SSID'}</b>
                    <br />Signal: {net.SIGNAL}% &nbsp;|&nbsp; Ch: {net.CHAN}
                    <br />BSSID: {net.BSSID}
                    <br />Security: {net.SECURITY}
                  </Popup>
                </Marker>
              </div>
            );
          })}
        </MapContainer>
      </div>

      {/* Legend */}
      <div className="flex items-center gap-6 px-6 py-3 bg-gray-900 border-t border-gray-800 text-xs text-gray-400">
        <span className="flex items-center gap-1"><span className="w-3 h-3 rounded-full bg-green-500 inline-block" /> Strong (&gt;70%)</span>
        <span className="flex items-center gap-1"><span className="w-3 h-3 rounded-full bg-orange-400 inline-block" /> Medium (40–70%)</span>
        <span className="flex items-center gap-1"><span className="w-3 h-3 rounded-full bg-red-500 inline-block" /> Weak (&lt;40%)</span>
        <span className="flex items-center gap-1"><span className="w-3 h-3 rounded-full bg-blue-500 inline-block" /> Scan base</span>
        <span className="ml-auto">{networks.length} networks plotted</span>
      </div>
    </div>
  );
}
