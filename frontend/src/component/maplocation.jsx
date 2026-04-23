import { MapContainer, TileLayer, Marker, Polyline, Popup } from 'react-leaflet';
import L from 'leaflet';

const signalColor = (signal) => {
  if (signal > -60) return 'green';
  if (signal > -75) return 'orange';
  return 'red';
};

// Small pointed marker icon
const pointedIcon = (color) =>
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
    shadowUrl:
      'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
    shadowSize: [28, 28],
  });

const BASE_LAT = 19.020914;
const BASE_LON = 72.855956;

function WifiMap({ networks }) {
  return (
    <MapContainer center={[BASE_LAT, BASE_LON]} zoom={15} style={{ height: 600 }}>
      <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
      {/* Base marker */}
      <Marker position={[BASE_LAT, BASE_LON]}>
        <Popup>
          <b>Scan Base Location</b>
          <br />
          {BASE_LAT}, {BASE_LON}
        </Popup>
      </Marker>
      {networks.map(
        (net, idx) =>
          net.LAT &&
          net.LON && (
            <>
              {/* Dotted line to base */}
              <Polyline
                key={`line-${idx}`}
                positions={[
                  [BASE_LAT, BASE_LON],
                  [net.LAT, net.LON],
                ]}
                pathOptions={{
                  color: signalColor(net.SIGNAL),
                  dashArray: '4 8',
                  weight: 2,
                  opacity: 0.7,
                }}
              />
              {/* Small pointed marker */}
              <Marker
                key={`marker-${idx}`}
                position={[net.LAT, net.LON]}
                icon={pointedIcon(signalColor(net.SIGNAL))}
              >
                <Popup>
                  <b>{net.SSID}</b>
                  <br />
                  Signal: {net.SIGNAL}
                  <br />
                  BSSID: {net.BSSID}
                  <br />
                  Channel: {net.CHAN}
                </Popup>
              </Marker>
            </>
          )
      )}
    </MapContainer>
  );
}
export default WifiMap;