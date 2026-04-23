import React, { useState, useEffect, useRef } from 'react';
import { ChevronLeft, Video, AlertCircle, Activity, Target, Clock } from 'lucide-react';
import { droneAPI } from '../Services/Operations/apis.jsx';

function DroneDetection({ onBack }) {
  const [detections, setDetections] = useState([]);
  const [stats, setStats] = useState(null);
  const [isRunning, setIsRunning] = useState(false);
  const [error, setError] = useState(null);
  const [confidence, setConfidence] = useState(0.35);
  const [isStopping, setIsStopping] = useState(false);
  const [isStarting, setIsStarting] = useState(true);
  const [streamKey, setStreamKey] = useState(0);
  const detectionIntervalRef = useRef(null);
  const statsIntervalRef = useRef(null);
  const statusIntervalRef = useRef(null);

  // Start detection when component mounts
  useEffect(() => {
    let isMounted = true;
    
    const initDetection = async () => {
      try {
        setError(null);
        setIsStarting(true);
        
        // First, check if detection is already running
        const status = await droneAPI.detectStatus();
        if (status.running || status.state === 'running') {
          // Detection is already running, just use it
          if (isMounted) {
            setIsRunning(true);
            setError(null); // Clear any errors
            setIsStarting(false);
            // Start fetching data
            fetchDetections();
            fetchStats();
          }
          return; // Don't try to start again
        }
        
        // Now start fresh detection
        try {
          const result = await droneAPI.detectStart({ confidence });
          if (isMounted) {
            // The success check isn't strictly necessary since api.post throws on error,
            // but we keep it for safety if apiConnector ever changes
            if (result && result.status === 'success') {
              // Wait a bit for detection to initialize
              await new Promise(resolve => setTimeout(resolve, 1000));
              
              // Check status to confirm it's running
              const newStatus = await droneAPI.detectStatus();
              if (newStatus.running || newStatus.state === 'running') {
                setIsRunning(true);
                setError(null); // Clear any previous errors
                // Start fetching data
                fetchDetections();
                fetchStats();
              } else {
                if (newStatus.last_error && !newStatus.last_error.includes('already running')) {
                  setError(newStatus.last_error || 'Detection failed to start');
                }
              }
            }
          }
        } catch (startErr) {
          if (isMounted) {
            // Catch the 400 error handled by apiConnector 
            if (startErr.message && startErr.message.includes('already running')) {
              await new Promise(resolve => setTimeout(resolve, 500));
              const actualStatus = await droneAPI.detectStatus();
              if (actualStatus.running || actualStatus.state === 'running') {
                setIsRunning(true);
                setError(null);
                fetchDetections();
                fetchStats();
              } else {
                setError(startErr.message || 'Failed to start detection');
              }
            } else {
              setError(startErr.message || 'Failed to start detection');
            }
          }
        }
      } catch (err) {
        if (isMounted) {
          setError(err.message || 'Failed to start detection');
        }
      } finally {
        if (isMounted) {
          setIsStarting(false);
        }
      }
    };
    
    initDetection();
    
    // Cleanup on unmount - ensure webcam stops
    return () => {
      isMounted = false;
      
      // Clear all intervals first
      if (detectionIntervalRef.current) {
        clearInterval(detectionIntervalRef.current);
        detectionIntervalRef.current = null;
      }
      if (statsIntervalRef.current) {
        clearInterval(statsIntervalRef.current);
        statsIntervalRef.current = null;
      }
      if (statusIntervalRef.current) {
        clearInterval(statusIntervalRef.current);
        statusIntervalRef.current = null;
      }
      
      // Stop detection (fire and forget - we're unmounting)
      stopDetection().catch(err => {
        console.error('Error stopping detection on unmount:', err);
      });
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Poll for detections and stats
  useEffect(() => {
    if (isRunning) {
      // Refresh stream key every 30 seconds to keep connection alive
      const streamRefreshInterval = setInterval(() => {
        setStreamKey(prev => prev + 1);
      }, 30000);

      // Fetch detections every 500ms
      detectionIntervalRef.current = setInterval(() => {
        fetchDetections();
      }, 500);

      // Fetch stats every 2 seconds
      statsIntervalRef.current = setInterval(() => {
        fetchStats();
      }, 2000);

      // Check status every 3 seconds
      statusIntervalRef.current = setInterval(() => {
        checkStatus();
      }, 3000);

      return () => {
        clearInterval(streamRefreshInterval);
        if (detectionIntervalRef.current) clearInterval(detectionIntervalRef.current);
        if (statsIntervalRef.current) clearInterval(statsIntervalRef.current);
        if (statusIntervalRef.current) clearInterval(statusIntervalRef.current);
      };
    } else {
      if (detectionIntervalRef.current) clearInterval(detectionIntervalRef.current);
      if (statsIntervalRef.current) clearInterval(statsIntervalRef.current);
      if (statusIntervalRef.current) clearInterval(statusIntervalRef.current);
    }

    return () => {
      if (detectionIntervalRef.current) clearInterval(detectionIntervalRef.current);
      if (statsIntervalRef.current) clearInterval(statsIntervalRef.current);
      if (statusIntervalRef.current) clearInterval(statusIntervalRef.current);
    };
  }, [isRunning]);

  const startDetection = async () => {
    try {
      setError(null);
      
      // Check if detection is already running
      const status = await droneAPI.detectStatus();
      if (status.running || status.state === 'running') {
        setError('Drone detection is already running.');
        setIsRunning(true);
        return;
      }
      
      const result = await droneAPI.detectStart({ confidence });
      if (result && result.status === 'success') {
        setIsRunning(true);
        // Wait a bit for detection to start
        setTimeout(() => {
          fetchDetections();
          fetchStats();
        }, 1000);
      }
    } catch (err) {
      if (err.message && err.message.includes('already running')) {
        setError(null);
        setIsRunning(true);
        fetchDetections();
        fetchStats();
      } else {
        setError(err.message || 'Failed to start detection');
      }
    }
  };

  const stopDetection = async () => {
    try {
      setIsStopping(true);
      // Clear intervals first
      if (detectionIntervalRef.current) {
        clearInterval(detectionIntervalRef.current);
        detectionIntervalRef.current = null;
      }
      if (statsIntervalRef.current) {
        clearInterval(statsIntervalRef.current);
        statsIntervalRef.current = null;
      }
      if (statusIntervalRef.current) {
        clearInterval(statusIntervalRef.current);
        statusIntervalRef.current = null;
      }
      
      await droneAPI.detectStop();
      setIsRunning(false);
      setDetections([]);
      setStats(null);
    } catch (err) {
      console.error('Error stopping detection:', err);
      // Still set running to false even if API call fails
      setIsRunning(false);
    } finally {
      setIsStopping(false);
    }
  };

  const fetchDetections = async () => {
    try {
      const data = await droneAPI.detectList(50);
      if (data.detections) {
        setDetections(data.detections);
      }
    } catch (err) {
      console.error('Error fetching detections:', err);
    }
  };

  const fetchStats = async () => {
    try {
      const data = await droneAPI.detectStats();
      setStats(data);
    } catch (err) {
      console.error('Error fetching stats:', err);
    }
  };

  const checkStatus = async () => {
    try {
      const status = await droneAPI.detectStatus();
      // Update running state based on actual status
      if (status.running || status.state === 'running') {
        setIsRunning(true);
        // Clear error if detection is actually running
        if (error && error.includes('already running')) {
          setError(null);
        }
      } else if (status.state === 'idle') {
        setIsRunning(false);
        // Don't set error for idle state
      } else if (status.state === 'error') {
        setIsRunning(false);
        if (status.last_error && !status.last_error.includes('already running')) {
          setError(status.last_error);
        }
      }
    } catch (err) {
      console.error('Error checking status:', err);
    }
  };

  const handleBack = async () => {
    // Prevent multiple clicks
    if (isStopping) return;
    
    // Stop detection and wait for it to complete
    await stopDetection();
    
    // Small delay to ensure backend has stopped
    await new Promise(resolve => setTimeout(resolve, 300));
    
    // Navigate back
    if (onBack) {
      onBack();
    }
  };

  const formatTime = (timestamp) => {
    try {
      const date = new Date(timestamp);
      return date.toLocaleTimeString();
    } catch {
      return timestamp;
    }
  };

  return (
    <div className="min-h-screen w-full bg-gradient-to-br from-slate-900 via-emerald-900 to-slate-900 p-6">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center gap-3">
            <button
              onClick={handleBack}
              disabled={isStopping}
              className="flex items-center gap-2 px-4 py-2 bg-slate-700 hover:bg-slate-600 rounded-lg text-slate-200 transition-all duration-200 hover:scale-105 disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:scale-100"
            >
              <ChevronLeft size={20} />
              {isStopping ? 'Stopping...' : 'Back'}
            </button>
            <div className="flex items-center gap-3">
              <Target className="text-emerald-400" size={32} />
              <h1 className="text-3xl font-bold text-white">Drone Detection</h1>
            </div>
          </div>
          
          <div className={`flex items-center gap-2 px-4 py-2 rounded-lg ${
            isStarting
              ? 'bg-yellow-900 text-yellow-300'
              : isRunning 
                ? 'bg-green-900 text-green-300' 
                : 'bg-red-900 text-red-300'
          }`}>
            <Activity size={20} className={(isRunning || isStarting) ? 'animate-pulse' : ''} />
            {isStarting ? 'Starting...' : isRunning ? 'Detecting' : 'Stopped'}
          </div>
        </div>

        {error && (
          <div className="mb-4 p-4 bg-red-900/50 border border-red-500 rounded-lg flex items-center gap-2 text-red-300">
            <AlertCircle size={20} />
            <span>{error}</span>
          </div>
        )}

        {/* Main Content */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Video Stream - Takes 2/3 of the width */}
          <div className="lg:col-span-2">
            <div className="bg-slate-800/50 backdrop-blur-sm border border-slate-700 rounded-xl p-6">
              <h2 className="text-xl font-semibold text-white mb-4 flex items-center gap-2">
                <Video className="text-emerald-400" size={24} />
                Live Webcam Feed
              </h2>
              
              <div className="relative bg-black rounded-lg overflow-hidden" style={{ aspectRatio: '16/9' }}>
                {isStarting ? (
                  <div className="w-full h-full flex items-center justify-center text-gray-400">
                    <div className="text-center">
                      <Activity size={64} className="mx-auto mb-4 opacity-50 animate-pulse" />
                      <p>Starting detection...</p>
                      <p className="text-sm mt-2 text-gray-500">Please wait</p>
                    </div>
                  </div>
                ) : isRunning ? (
                  <img
                    key={`stream-${isRunning}-${streamKey}`}
                    src={`${droneAPI.detectStream()}?t=${Date.now()}`}
                    alt="Drone Detection Stream"
                    className="w-full h-full object-contain"
                    style={{ 
                      imageRendering: 'auto',
                      backgroundColor: '#000'
                    }}
                    onLoad={() => {
                      // Clear any stream-related errors on successful load
                      if (error && (error.includes('stream') || error.includes('already running'))) {
                        setError(null);
                      }
                    }}
                    onError={(e) => {
                      console.error('Stream error, retrying...');
                      // Retry after a delay with new timestamp to force reload
                      const retryCount = parseInt(e.target.getAttribute('data-retry') || '0');
                      if (retryCount < 5) {
                        e.target.setAttribute('data-retry', (retryCount + 1).toString());
                        setTimeout(() => {
                          e.target.src = `${droneAPI.detectStream()}?t=${Date.now()}`;
                        }, 1000);
                      } else {
                        console.error('Stream failed after multiple retries');
                        setError('Unable to load video stream. Please check camera connection.');
                      }
                    }}
                  />
                ) : (
                  <div className="w-full h-full flex items-center justify-center text-gray-400">
                    <div className="text-center">
                      <Video size={64} className="mx-auto mb-4 opacity-50" />
                      <p>Detection stopped. Click back to return.</p>
                    </div>
                  </div>
                )}
              </div>

              {/* Stats Bar */}
              {stats && (
                <div className="mt-4 grid grid-cols-3 gap-4">
                  <div className="bg-slate-700/50 rounded-lg p-3 text-center">
                    <div className="text-2xl font-bold text-emerald-400">{stats.total}</div>
                    <div className="text-xs text-gray-400">Total Detections</div>
                  </div>
                  <div className="bg-slate-700/50 rounded-lg p-3 text-center">
                    <div className="text-2xl font-bold text-blue-400">{stats.unique_frames}</div>
                    <div className="text-xs text-gray-400">Unique Frames</div>
                  </div>
                  <div className="bg-slate-700/50 rounded-lg p-3 text-center">
                    <div className="text-2xl font-bold text-purple-400">
                      {(stats.avg_confidence * 100).toFixed(1)}%
                    </div>
                    <div className="text-xs text-gray-400">Avg Confidence</div>
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Detections List - Takes 1/3 of the width */}
          <div className="lg:col-span-1">
            <div className="bg-slate-800/50 backdrop-blur-sm border border-slate-700 rounded-xl p-6 h-full">
              <h2 className="text-xl font-semibold text-white mb-4 flex items-center gap-2">
                <Target className="text-emerald-400" size={24} />
                Detected Drones ({detections.length})
              </h2>
              
              <div className="space-y-3 max-h-[calc(100vh-300px)] overflow-y-auto">
                {detections.length === 0 ? (
                  <div className="text-center py-8 text-gray-400">
                    <Target size={48} className="mx-auto mb-4 opacity-50" />
                    <p>No drones detected yet</p>
                    <p className="text-sm mt-2">Waiting for detections...</p>
                  </div>
                ) : (
                  detections.slice().reverse().map((detection, idx) => (
                    <div
                      key={`${detection.id}-${idx}`}
                      className="bg-slate-700/50 border border-emerald-500/30 rounded-lg p-4 hover:border-emerald-500/50 transition-all"
                    >
                      <div className="flex items-start justify-between mb-2">
                        <div className="flex items-center gap-2">
                          <div className="w-3 h-3 bg-emerald-400 rounded-full animate-pulse"></div>
                          <span className="text-sm font-semibold text-white">
                            Detection #{detection.id}
                          </span>
                        </div>
                        <span className="text-xs text-emerald-400 font-medium">
                          {(detection.confidence * 100).toFixed(1)}%
                        </span>
                      </div>
                      
                      <div className="space-y-1 text-xs text-gray-300">
                        <div className="flex items-center gap-2">
                          <Clock size={12} />
                          <span>{formatTime(detection.timestamp)}</span>
                        </div>
                        
                        <div className="grid grid-cols-2 gap-2 mt-2 pt-2 border-t border-slate-600">
                          <div>
                            <span className="text-gray-400">Position:</span>
                            <div className="text-white">
                              ({detection.center.x}, {detection.center.y})
                            </div>
                          </div>
                          <div>
                            <span className="text-gray-400">Size:</span>
                            <div className="text-white">
                              {detection.width} × {detection.height}
                            </div>
                          </div>
                          <div>
                            <span className="text-gray-400">Area:</span>
                            <div className="text-white">{detection.area} px²</div>
                          </div>
                          <div>
                            <span className="text-gray-400">BBox:</span>
                            <div className="text-white text-[10px]">
                              [{detection.bbox.x1}, {detection.bbox.y1}]
                            </div>
                          </div>
                        </div>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default DroneDetection;

