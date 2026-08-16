import asyncio
import datetime
import os
import random
import requests
import uvicorn

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from engine.market_data import CoinbaseMarketData

from engine.order_blocks import OrderBlockEngine
from engine.heatmap import HeatmapEngine
order_block_engine = OrderBlockEngine()
heatmap_engine = HeatmapEngine()


app = FastAPI(
    title="Live Trading Engine - Tesla Optimized"
)

market_data = CoinbaseMarketData("BTC-USD")

# Setup static files folder for custom MP3s
os.makedirs("static", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

# ============================================================
# ANALYSIS ENGINES
# Fail clearly if a required engine is unavailable.
# Never substitute fake market logic.
# ============================================================

from engine.signal_engine import SignalEngine
from engine.risk import RiskEngine
from engine.structure import StructureEngine
from engine.candle_aggregator import (
    CandleAggregator,
    VolumeProfileEngine,
)

signal_engine = SignalEngine()
risk_engine = RiskEngine()



aggregator = CandleAggregator(
    timeframe_seconds=60,
    max_candles=200,
)

vp_engine = VolumeProfileEngine()
structure_engine = StructureEngine()
order_block_engine = OrderBlockEngine()

fib_history_1m = aggregator.fetch_1m_history(6000)
fib_candles_4h = aggregator.build_4h_candles(fib_history_1m)
fib_structure_4h = StructureEngine().analyze(fib_candles_4h)





price_buffer = []

html_content = """<!DOCTYPE html>
<html lang="en">
<head>
    <link rel="icon" href="data:,">
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Trading Engine Dashboard</title>
    <script type="text/javascript" src="https://s3.tradingview.com/tv.js"></script>
    <style>
        * {
            box-sizing: border-box;
        }

        html,
        body {
            width: 100%;
            height: 100vh;
            max-height: 100vh;
            overflow: hidden;
            background: #0b0e14;
            color: #fff;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            margin: 0;
            padding: 0;
        }

        /* =========================================================
        TOP BANNER
        ========================================================= */

        .mission-banner {
            background: #131722;
            padding: 3px 8px;
            text-align: center;
            color: #0ecb81;
            font-style: italic;
            font-weight: bold;
            font-size: 11px;
            border-bottom: 1px solid #2a2e39;
            height: 22px;
            line-height: 16px;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        /* =========================================================
        MAIN DASHBOARD
        ========================================================= */

        .dashboard-grid {
            display: grid;
            grid-template-columns: 2fr 1fr;
            gap: 6px;
            padding: 6px;
            width: 100%;
            height: calc(100vh - 22px);
        }

        .column {
            display: flex;
            flex-direction: column;
            gap: 6px;
            height: 100%;
            min-height: 0;
            overflow: hidden;
        }

        /* =========================================================
        GENERAL PANELS
        ========================================================= */

        .panel {
            background: #131722;
            border: 1px solid #2a2e39;
            border-radius: 6px;
            padding: 6px 8px;
            display: flex;
            flex-direction: column;
            width: 100%;
            min-height: 0;
            overflow: hidden;
        }

        .panel-header {
            font-weight: bold;
            margin-bottom: 4px;
            color: #d1d4dc;
            font-size: 11px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-shrink: 0;
        }

        /* =========================================================
        CHART
        ========================================================= */

        #chart-panel {
            flex: 1 1 auto;
            min-height: 0;
            display: flex;
            flex-direction: column;
        }

        #chart-wrapper {
            position: relative;
            flex: 1;
            width: 100%;
            min-height: 0;
        }

        #tradingview_chart {
            position: absolute;
            inset: 0;
        }

        /* =========================================================
        MUSIC VISUALIZER
        ========================================================= */

        #visualizer-panel {
            height: 145px;
            min-height: 145px;
            flex: 0 0 145px;
        }

        #music-box-container {
            width: 100%;
            height: 90px;
            background: radial-gradient(circle at center, #111422 0%, #030407 100%);
            border-radius: 4px;
            position: relative;
            overflow: hidden;
            border: 1px solid #2a2e39;
        }

        /* =========================================================
        RIGHT COLUMN METRICS
        ========================================================= */

        .metrics-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 4px;
            width: 100%;
        }

        .metric-box {
            background: #1e222d;
            padding: 4px 6px;
            border-radius: 4px;
            border-left: 3px solid #3b82f6;
            word-break: break-word;
            display: flex;
            flex-direction: column;
            justify-content: center;
        }

        .metric-title {
            font-size: 9px;
            color: #848e9c;
            text-transform: uppercase;
        }

        .metric-value {
            font-size: 12px;
            font-weight: bold;
            margin-top: 2px;
        }

        .loading {
            color: #f59e0b;
            font-style: italic;
        }

        .value {
            color: #0ecb81;
        }

        .list-box {
            background: #1e222d;
            padding: 4px 8px;
            border-radius: 4px;
            font-family: monospace;
            font-size: 10px;
            width: 100%;
            line-height: 1.2;
            display: flex;
            flex-direction: column;
            gap: 2px;
        }

        /* =========================================================
        TIME & SALES
        ========================================================= */

        #tape-panel {
            flex: 1 1 auto;
            min-height: 140px;
            display: flex;
            flex-direction: column;
        }

        .tape-container {
            flex: 1;
            min-height: 0;
            overflow-y: auto;
            overflow-x: hidden;
            display: flex;
            flex-direction: column;
        }

        .tape-header-row,
        .tape-row {
            display: grid;
            grid-template-columns: 60px 1fr 65px;
            padding: 2px 6px;
            border-bottom: 1px solid #2a2e39;
            align-items: center;
            font-size: 11px;
        }

        .tape-header-row {
            background: #131722;
            color: #848e9c;
            font-weight: bold;
            position: sticky;
            top: 0;
            z-index: 2;
        }

        .tape-row.bull div {
            color: #0ecb81 !important;
        }

        .tape-row.bear div {
            color: #f6465d !important;
        }

        .tape-row.neutral div {
            color: #848e9c !important;
        }

        .tape-row.large-print.bull {
            background: linear-gradient(
                90deg,
                rgba(255, 215, 0, 0.45),
                rgba(14, 203, 129, 0.30)
            ) !important;
            border-left: 3px solid #ffd700;
        }

        .tape-row.large-print.bull div {
            color: #ffd700 !important;
            font-weight: bold;
        }

        .tape-row.large-print.bear {
            background: linear-gradient(
                90deg,
                rgba(255, 215, 0, 0.45),
                rgba(246, 70, 93, 0.30)
            ) !important;
            border-left: 3px solid #ffd700;
        }

        .tape-row.large-print.bear div {
            color: #ffd700 !important;
            font-weight: bold;
        }

        /* =========================================================
        MUSIC BUTTONS
        ========================================================= */

        .music-ctrl-btn {
            background: #1e222d;
            border: 1px solid #2a2e39;
            color: #fff;
            padding: 4px 8px;
            border-radius: 4px;
            cursor: pointer;
            font-size: 11px;
            font-weight: bold;
            transition: 0.2s;
        }

        .music-ctrl-btn:hover {
            background: #2a2e39;
            border-color: #3b82f6;
        }

        /* =========================================================
        CONNECTION STATUS
        ========================================================= */

        #status-banner {
            display: none;
            background: #f6465d;
            color: white;
            padding: 4px;
            text-align: center;
            font-size: 11px;
            font-weight: bold;
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            z-index: 9999;
        }

        /* =========================================================
        TESLA / SHORT WIDE SCREEN
        ========================================================= */

        @media (min-width: 1000px) and (max-height: 900px) {

            .dashboard-grid {
                gap: 4px;
                padding: 4px;
            }

            .column {
                gap: 4px;
            }

            .panel {
                padding: 4px 6px;
            }

            .panel-header {
                font-size: 10px;
                margin-bottom: 2px;
            }

            #visualizer-panel {
                height: 118px;
                min-height: 118px;
                flex-basis: 118px;
            }

            #music-box-container {
                height: 68px;
            }

            .metric-title {
                font-size: 8px;
            }

            .metric-value {
                font-size: 10px;
            }

            .list-box {
                font-size: 9px;
                padding: 3px 6px;
                gap: 1px;
            }

            .tape-header-row,
            .tape-row {
                font-size: 9px;
                padding: 1px 5px;
                grid-template-columns: 54px 1fr 58px;
            }

            /* TESLA RIGHT COLUMN FIT */
            .dashboard-grid > .column:last-child {
                gap: 3px !important;
            }

            .dashboard-grid > .column:last-child .panel {
                padding: 3px 5px !important;
            }

            .dashboard-grid > .column:last-child .panel-header {
                font-size: 9px !important;
                margin-bottom: 2px !important;
            }

            .dashboard-grid > .column:last-child .list-box {
                font-size: 8px !important;
                line-height: 1.05 !important;
                padding: 2px 5px !important;
                gap: 0 !important;
            }

            .dashboard-grid > .column:last-child .metric-title {
                font-size: 8px !important;
            }

            .dashboard-grid > .column:last-child .metric-value {
                font-size: 9px !important;
            }

            #tape-panel {
                min-height: 100px !important;
            }
        }

        /* =========================================================
        PHONE
        ========================================================= */

        @media (max-width: 600px) {

            html,
            body {
                height: auto;
                max-height: none;
                overflow-y: auto;
                overflow-x: hidden;
            }

            .dashboard-grid {
                display: flex;
                flex-direction: column;
                height: auto;
            }

            .column {
                height: auto;
                overflow: visible;
            }

            #chart-panel {
                height: 450px;
                flex: none;
            }

            #chart-wrapper {
                height: 100%;
            }

            #visualizer-panel {
                height: 145px;
                min-height: 145px;
                flex-basis: 145px;
            }

            #tape-panel {
                height: 350px;
                flex: none;
            }

            /* TESLA RIGHT COLUMN HEIGHT FIT */
            .dashboard-grid > .column:last-child {
                gap: 3px !important;
            }

            .dashboard-grid > .column:last-child .panel {
                padding-top: 3px !important;
                padding-bottom: 3px !important;
            }

            .dashboard-grid > .column:last-child .panel-header {
                margin-bottom: 1px !important;
            }

            .dashboard-grid > .column:last-child .list-box {
                padding-top: 2px !important;
                padding-bottom: 2px !important;
                line-height: 1 !important;
            }

            #tape-panel {
                min-height: 85px !important;
            }

            /* TESLA — SHORTER RIGHT SIDEBAR */
            .dashboard-grid > .column:last-child {
                height: 82% !important;
                max-height: 82% !important;
                align-self: flex-start;
                overflow: hidden !important;
            }

            #tape-panel {
                flex: 1 1 auto !important;
                min-height: 80px !important;
            }

            
        }


    </style>
</head>
<body>
    <div id="status-banner">⚠️ Connection Lost - Reconnecting...</div>
    <div class="mission-banner">
        "A thousand-year bond isn't built on a single day of success; it's built on staying 'Stayin' Alive' through every storm until the infrastructure of our dreams becomes reality."
    </div>
    <div class="dashboard-grid">
        <!-- LEFT COLUMN -->
        <div class="column">
            <div id="chart-panel" class="panel">
                <div class="panel-header">📈 TradingView Live Chart</div>
                <div id="chart-wrapper">
                    <div id="tradingview_chart"></div>
                </div>
            </div>

            <div id="visualizer-panel" class="panel">
                <div class="panel-header">
                    🎵 3D Music-Reactive Visualizer 
                    <span id="track-title" style="font-size: 10px; color: #f0b90b; font-family: monospace;">Track 1: song1</span>
                </div>
                <div id="music-box-container" style="width: 100%; height: 90px; background: radial-gradient(circle at center, #111422 0%, #030407 100%); border-radius: 4px; position: relative; overflow: hidden; border: 1px solid #2a2e39;"></div>
                <div style="display: flex; justify-content: center; align-items: center; gap: 6px; margin-top: 6px; flex-wrap: nowrap;">
                    <button id="btn-prev" class="music-ctrl-btn" title="Previous Track" style="font-size: 18px; padding: 2px 8px;">⏪</button>
                    <button id="btn-play-pause" class="music-ctrl-btn" style="background: #0ecb81; color: #000; min-width: 80px;">▶ PLAY</button>
                    <button id="btn-next" class="music-ctrl-btn" title="Next Track" style="font-size: 18px; padding: 2px 8px;">⏩</button>
                    <button id="btn-loop" class="music-ctrl-btn" style="background: #1e222d; border-color: #848e9c; color: #848e9c;" title="Auto Play Loop">🔁 LOOP: OFF</button>
                </div>
            </div>
        </div>

        <!-- RIGHT COLUMN -->
        <div class="column">
            <div class="panel" style="flex-shrink:0;">
                <div class="panel-header">⚡ Live Engine Metrics</div>

                <div style="
                    display:grid;
                    grid-template-columns: 1fr 1fr;
                    gap:6px 12px;
                    padding:8px;
                    font-size:11px;
                ">

                    <div style="color:#64748b;">PRICE</div>
                    <div id="price"
                        class="loading"
                        style="color:#22d3ee;font-weight:bold;text-align:right;">
                        Loading...
                    </div>

                    <div style="color:#64748b;">SIGNAL</div>
                    <div id="signal"
                        class="loading"
                        style="color:#facc15;font-weight:bold;text-align:right;">
                        Loading...
                    </div>

                    <div style="
                        grid-column:1 / -1;
                        border-top:1px solid #243244;
                        margin:2px 0;
                    "></div>

                    <div style="color:#64748b;">TREND</div>
                    <div id="trend"
                        class="loading"
                        style="color:#22d3ee;font-weight:bold;text-align:right;">
                        Loading...
                    </div>

                    <div style="color:#64748b;">CONFIDENCE</div>
                    <div id="confidence"
                        class="loading"
                        style="color:#fff;font-weight:bold;text-align:right;">
                        Loading...
                    </div>

                    <div style="
                        grid-column:1 / -1;
                        border-top:1px solid #243244;
                        margin:2px 0;
                    "></div>

                    <div style="color:#64748b;">RSI (14)</div>
                    <div id="rsi"
                        class="loading"
                        style="color:#22d3ee;font-weight:bold;text-align:right;">
                        Loading...
                    </div>

                    <div style="color:#64748b;">BUY / SELL</div>
                    <div id="buy-sell-ratio"
                        class="loading"
                        style="color:#22c55e;font-weight:bold;text-align:right;">
                        50% / 50%
                    </div>

                </div>
            </div>
                
            <div class="panel" style="flex-shrink:0;">
                <div class="panel-header">⚡ 4H Fibonacci</div>

                <div id="fib-box"
                    style="
                        display:grid;
                        grid-template-columns: 1fr 1fr;
                        gap:5px 12px;
                        padding:8px;
                        font-size:11px;
                    ">

                    <div style="color:#64748b;">TIMEFRAME</div>
                    <div id="fib-tf"
                        style="color:#22d3ee;font-weight:bold;text-align:right;">
                        4H
                    </div>

                    <div style="color:#64748b;">TREND</div>
                    <div id="fib-trend"
                        style="color:#fff;font-weight:bold;text-align:right;">
                        Loading...
                    </div>

                    <div style="color:#64748b;">DIRECTION</div>
                    <div id="fib-direction"
                        style="color:#fff;font-weight:bold;text-align:right;">
                        Loading...
                    </div>

                    <div style="
                        grid-column:1 / -1;
                        border-top:1px solid #243244;
                        margin:3px 0;
                    "></div>

                    <div style="color:#94a3b8;">0%</div>
                    <div id="fib-0"
                        class="loading"
                        style="color:#fff;font-weight:bold;text-align:right;">
                        --
                    </div>

                    <div style="color:#94a3b8;">23.6%</div>
                    <div id="fib-236"
                        class="loading"
                        style="color:#fff;font-weight:bold;text-align:right;">
                        --
                    </div>

                    <div style="color:#94a3b8;">38.2%</div>
                    <div id="fib-382"
                        class="loading"
                        style="color:#fff;font-weight:bold;text-align:right;">
                        --
                    </div>

                    <div style="color:#facc15;font-weight:bold;">50%</div>
                    <div id="fib-50"
                        class="loading"
                        style="color:#facc15;font-weight:bold;text-align:right;">
                        --
                    </div>

                    <div style="color:#22d3ee;font-weight:bold;">61.8%</div>
                    <div id="fib-618"
                        class="loading"
                        style="color:#22d3ee;font-weight:bold;text-align:right;">
                        --
                    </div>

                    <div style="color:#94a3b8;">78.6%</div>
                    <div id="fib-786"
                        class="loading"
                        style="color:#fff;font-weight:bold;text-align:right;">
                        --
                    </div>

                    <div style="color:#94a3b8;">100%</div>
                    <div id="fib-100"
                        class="loading"
                        style="color:#fff;font-weight:bold;text-align:right;">
                        --
                    </div>

                </div>
            </div>

            <div class="panel" style="flex-shrink:0;">
                <div class="panel-header">📊 4H Volume Profile</div>

                <div id="vp-box"
                    style="
                        display:grid;
                        grid-template-columns: 1fr 1fr;
                        gap:6px 12px;
                        padding:8px;
                        font-size:11px;
                    ">

                    <div style="color:#64748b;">VAH</div>
                    <div id="vp-vah"
                        class="loading"
                        style="color:#22d3ee;font-weight:bold;text-align:right;">--</div>

                    <div style="color:#64748b;">POC</div>
                    <div id="vp-poc"
                        class="loading"
                        style="color:#facc15;font-weight:bold;text-align:right;">--</div>

                    <div style="color:#64748b;">VAL</div>
                    <div id="vp-val"
                        class="loading"
                        style="color:#60a5fa;font-weight:bold;text-align:right;">--</div>

                </div>
            </div>
            <div class="panel" style="flex-shrink: 0;">
                <div class="panel" style="flex-shrink:0;">
                    <div class="panel-header">📦 Order Blocks & Heatmap</div>

                    <div id="order-blocks-box"
                        style="
                            display:grid;
                            grid-template-columns: 1fr 1.4fr;
                            gap:6px 12px;
                            padding:8px;
                            font-size:11px;
                        ">

                        <div style="color:#64748b;">STATUS</div>
                        <div id="ob-status"
                            class="loading"
                            style="color:#22d3ee;font-weight:bold;text-align:right;">
                            Loading...
                        </div>

                        <div style="color:#22c55e;">BULLISH OB</div>
                        <div id="ob-bullish"
                            class="loading"
                            style="color:#22c55e;font-weight:bold;text-align:right;">
                            --
                        </div>

                        <div style="color:#ef4444;">BEARISH OB</div>
                        <div id="ob-bearish"
                            class="loading"
                            style="color:#ef4444;font-weight:bold;text-align:right;">
                            --
                        </div>

                        <div style="
                            grid-column:1 / -1;
                            border-top:1px solid #243244;
                            margin:3px 0;
                        "></div>

                        <div style="color:#f59e0b;">HEATMAP</div>
                        <div id="ob-heatmap"
                            class="loading"
                            style="color:#fff;font-weight:bold;text-align:right;">
                            Calibrating...
                        </div>

                    </div>
                </div>

            <div id="tape-panel" class="panel">
                <div class="panel-header">⌚ Time & Sales Tape</div>
                <div class="tape-container" id="tape-box">
                    <div class="tape-header-row">
                        <div>TIME</div>
                        <div style="text-align: right;">PRICE</div>
                        <div style="text-align: right;">SIZE</div>
                    </div>
                    <div id="tape-rows-container"></div>
                </div>
            </div>
        </div>
    </div>

    <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
    <script>
        // 1. TRADINGVIEW WIDGET
        try {
            if (typeof TradingView !== 'undefined') {
                new TradingView.widget({
                    "autosize": true,
                    "symbol": "COINBASE:BTCUSD",
                    "interval": "1",
                    "timezone": "Etc/UTC",
                    "theme": "dark",
                    "style": "1",
                    "locale": "en",
                    "toolbar_bg": "#f1f3f6",
                    "hide_side_toolbar": false,
                    "container_id": "tradingview_chart"
                });
            }
        } catch (e) {
            console.warn("TradingView failed to load:", e);
        }

        // 2. 3D VISUALIZER WITH RESIZE HANDLER
        let btcMesh, xrpMesh, icpMesh, analyser, dataArray, clock;
        let isPlaying = false, isLooping = false, currentTrackIdx = 0;
        let targetScaleBtc = 1.0, currentScaleBtc = 1.0;
        let targetScaleXrp = 1.0, currentScaleXrp = 1.0;
        let targetScaleIcp = 1.0, currentScaleIcp = 1.0;
        let camera, renderer;

        try {
            if (typeof THREE !== 'undefined') {
                const container = document.getElementById('music-box-container');
                const scene = new THREE.Scene();
                scene.fog = new THREE.FogExp2(0x05070d, 0.08);

                camera = new THREE.PerspectiveCamera(60, container.clientWidth / container.clientHeight, 0.1, 1000);
                renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
                renderer.setSize(container.clientWidth, container.clientHeight);
                renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
                container.appendChild(renderer.domElement);

                scene.add(new THREE.AmbientLight(0x222638, 2.0));
                
                const pl1 = new THREE.PointLight(0xf0b90b, 5, 30); pl1.position.set(-3, 3, 3); scene.add(pl1);
                const pl2 = new THREE.PointLight(0x00f3ff, 5, 30); pl2.position.set(3, -3, 3); scene.add(pl2);
                const dl = new THREE.DirectionalLight(0xffffff, 1.5); dl.position.set(0, 5, 5); scene.add(dl);
                
                const grid = new THREE.GridHelper(15, 20, 0x00f3ff, 0x1f2430);
                grid.position.y = -1.8;
                scene.add(grid);

                const crystalMat = new THREE.MeshPhysicalMaterial({
                    color: 0xffffff, transmission: 0.9, opacity: 1, metalness: 0.2, roughness: 0.05, ior: 2.0
                });
                btcMesh = new THREE.Mesh(new THREE.OctahedronGeometry(0.85, 0), crystalMat);
                const edges1 = new THREE.EdgesGeometry(new THREE.OctahedronGeometry(0.85, 0));
                btcMesh.add(new THREE.LineSegments(edges1, new THREE.LineBasicMaterial({ color: 0xf0b90b })));
                
                const inverseOcta = new THREE.Mesh(new THREE.OctahedronGeometry(0.85, 0), crystalMat);
                inverseOcta.rotation.set(Math.PI/2, 0, Math.PI/4);
                btcMesh.add(inverseOcta);
                btcMesh.position.x = -3.8; scene.add(btcMesh);

                const iridMat = new THREE.MeshStandardMaterial({
                    color: 0x3b82f6, metalness: 0.9, roughness: 0.1, wireframe: true
                });
                xrpMesh = new THREE.Mesh(new THREE.IcosahedronGeometry(1.0, 2), iridMat);
                const innerCore = new THREE.Mesh(new THREE.IcosahedronGeometry(0.65, 1), new THREE.MeshStandardMaterial({ color: 0x1e222d, metalness: 1, roughness: 0.2 }));
                xrpMesh.add(innerCore);
                xrpMesh.position.x = 0; scene.add(xrpMesh);

                const knotMat = new THREE.MeshPhysicalMaterial({
                    color: 0xb000ff, transmission: 0.8, metalness: 0.2, roughness: 0.1
                });
                icpMesh = new THREE.Mesh(new THREE.TorusKnotGeometry(0.55, 0.22, 128, 32), knotMat);
                icpMesh.position.x = 3.8; scene.add(icpMesh);

                camera.position.z = 5.2;
                clock = new THREE.Clock();

                window.addEventListener('resize', () => {
                    if (container && camera && renderer) {
                        const width = container.clientWidth;
                        const height = container.clientHeight;
                        camera.aspect = width / height;
                        camera.updateProjectionMatrix();
                        renderer.setSize(width, height);
                    }
                });

                function animate() {
                    requestAnimationFrame(animate);
                    let time = clock ? clock.getElapsedTime() : 0;

                    if (btcMesh) { btcMesh.rotation.x = time * 0.4; btcMesh.rotation.y = time * 0.6; }
                    if (xrpMesh) { xrpMesh.rotation.y = time * 0.5; xrpMesh.rotation.z = time * 0.3; }
                    if (icpMesh) { icpMesh.rotation.x = time * 0.5; icpMesh.rotation.y = time * 0.4; }

                    if (isPlaying && analyser && dataArray) {
                        analyser.getByteFrequencyData(dataArray);
                        let bass = dataArray[4] / 255.0;  
                        let mid = dataArray[24] / 255.0;  
                        let high = dataArray[45] / 255.0; 
                        
                        targetScaleBtc = 1.0 + (bass * 0.65);
                        targetScaleXrp = 1.0 + (mid * 0.55);
                        targetScaleIcp = 1.0 + (high * 0.55);
                    } else {
                        let idle = 1.0 + Math.sin(time * 3) * 0.04;
                        targetScaleBtc = idle; targetScaleXrp = idle; targetScaleIcp = idle;
                    }

                    currentScaleBtc += (targetScaleBtc - currentScaleBtc) * 0.3;
                    currentScaleXrp += (targetScaleXrp - currentScaleXrp) * 0.3;
                    currentScaleIcp += (targetScaleIcp - currentScaleIcp) * 0.3;

                    if (btcMesh) btcMesh.scale.set(currentScaleBtc, currentScaleBtc, currentScaleBtc);
                    if (xrpMesh) xrpMesh.scale.set(currentScaleXrp, currentScaleXrp, currentScaleXrp);
                    if (icpMesh) icpMesh.scale.set(currentScaleIcp, currentScaleIcp, currentScaleIcp);

                    renderer.render(scene, camera);
                }
                animate();
            }
        } catch (e) {
            console.warn("3D Visualizer failed to initialize:", e);
        }

        // 3. AUDIO CONTROLLER
        let currentAudio = new Audio();
        currentAudio.crossOrigin = "anonymous";
        let audioCtx = null;

        const tracks = [
            { name: "Track 1: Bridge to the Moon", src: "/static/song1.mp3" },
            { name: "Track 2: Commander in the Night", src: "/static/song2.mp3" },
            { name: "Track 3: The_Ledger_Is_Signed", src: "/static/song3.mp3" },
            { name: "Track 4: The_Golden_Seal", src: "/static/song4.mp3" },
            { name: "Track 5: yellow_ring_spinning", src: "/static/song5.mp3" },
            { name: "Track 6: The_Soft_Mistake", src: "/static/song6.mp3" },
            { name: "Track 7: Fort_Wayne_Nupo_light", src: "/static/song7.mp3" },
            { name: "Track 8: The_Chaos_is_Divine", src: "/static/song8.mp3" },
            { name: "Track 9: The_Math_Can_Wait", src: "/static/song9.mp3" },
            { name: "Track 10: The_Seven_We_Kept", src: "/static/song10.mp3" },
            { name: "Track 11: Velvet_Wire", src: "/static/song11.mp3" },
            { name: "Track 12: Glass_and_Steel", src: "/static/song12.mp3" },
            { name: "Track 13: 🎵 Block by Block (1000 Year Ride)", src: "/static/song13.mp3" },
            { name: "Track 14: Roadside Liquidity (Commander's Engine Mix)", src: "/static/song14.mp3" },
            { name: "Track 15: Cypher V9_ Asphalt & Algorithm", src: "/static/song15.mp3" },
            { name: "Track 16: NOTHING CAN STOP THE CODE", src: "/static/song16.mp3" },
            { name: "Track 17: Stayin' Live (The Vector Mix)", src: "/static/song17.mp3" },
            { name: "Track 18: #NOTHING CAN STOP THE CODE ### Patch Live - Heart Vault", src: "/static/song18.mp3"} 
        ];

        function initAudioAnalyzer() {
            try {
                if (!audioCtx) {
                    const AudioContext = window.AudioContext || window.webkitAudioContext;
                    audioCtx = new AudioContext();
                    analyser = audioCtx.createAnalyser();
                    analyser.fftSize = 256;
                    analyser.smoothingTimeConstant = 0.8;
                    
                    let source = audioCtx.createMediaElementSource(currentAudio);
                    source.connect(analyser);
                    analyser.connect(audioCtx.destination);
                    
                    dataArray = new Uint8Array(analyser.frequencyBinCount);
                }
                if (audioCtx.state === 'suspended') audioCtx.resume();
            } catch(e) {
                console.warn("Web Audio API restricted/unsupported:", e);
            }
        }

        function playTrack() {
            let track = tracks[currentTrackIdx];
            document.getElementById('track-title').innerText = track.name;
            currentAudio.src = track.src;
            currentAudio.loop = isLooping;
            initAudioAnalyzer();
            currentAudio.play().then(() => {
                isPlaying = true;
                document.getElementById('btn-play-pause').innerText = "⏸ PAUSE";
                document.getElementById('btn-play-pause').style.background = "#f6465d";
            }).catch(e => {
                document.getElementById('track-title').innerText = "Place MP3s in /static/";
            });
            currentAudio.onended = () => {
                if (!isLooping) {
                    currentTrackIdx = (currentTrackIdx + 1) % tracks.length;
                    playTrack();
                }
            };
        }

        document.getElementById('btn-play-pause').addEventListener('click', () => {
            if (!isPlaying) {
                if (!currentAudio.src) playTrack(); 
                else {
                    initAudioAnalyzer();
                    currentAudio.play().catch(() => {});
                    isPlaying = true;
                    document.getElementById('btn-play-pause').innerText = "⏸ PAUSE";
                    document.getElementById('btn-play-pause').style.background = "#f6465d";
                }
            } else {
                currentAudio.pause();
                isPlaying = false;
                document.getElementById('btn-play-pause').innerText = "▶ PLAY";
                document.getElementById('btn-play-pause').style.background = "#0ecb81";
            }
        });

        document.getElementById('btn-next').addEventListener('click', () => {
            currentTrackIdx = (currentTrackIdx + 1) % tracks.length;
            if(isPlaying) playTrack();
            else { currentAudio.src = tracks[currentTrackIdx].src; document.getElementById('track-title').innerText = tracks[currentTrackIdx].name; }
        });

        document.getElementById('btn-prev').addEventListener('click', () => {
            currentTrackIdx = (currentTrackIdx - 1 + tracks.length) % tracks.length;
            if(isPlaying) playTrack();
            else { currentAudio.src = tracks[currentTrackIdx].src; document.getElementById('track-title').innerText = tracks[currentTrackIdx].name; }
        });

        document.getElementById('btn-loop').addEventListener('click', () => {
            isLooping = !isLooping;
            currentAudio.loop = isLooping;
            const btn = document.getElementById('btn-loop');
            if(isLooping) {
                btn.style.background = "#3b82f6";
                btn.style.borderColor = "#3b82f6";
                btn.style.color = "#fff";
                btn.innerText = "🔁 LOOP: ON";
            } else {
                btn.style.background = "#1e222d";
                btn.style.borderColor = "#848e9c";
                btn.style.color = "#848e9c";
                btn.innerText = "🔁 LOOP: OFF";
            }
        });

        // 4. WEBSOCKET WITH AUTO-RECONNECT
        let isFirstLoad = true;
        let lastRecordedPrice = null;
        let totalBuyVolume = 0;
        let totalSellVolume = 0;
        let recentTradeSizes = [];
        let lastProcessedTradeId = null;

        function updateText(id, newValue) {
            const el = document.getElementById(id);
            if (el && el.textContent !== String(newValue)) {
                el.textContent = newValue;
            }
        }

        let ws;
        function connectWebSocket() {
            const protocol = window.location.protocol === "https:" ? "wss://" : "ws://";
            ws = new WebSocket(protocol + window.location.host + "/ws");

            ws.onopen = function() {
                document.getElementById('status-banner').style.display = 'none';
            };

            ws.onmessage = function(event) {
                try {
                    const data = JSON.parse(event.data);
                    const currentPrice = Number(data.price);
                    const tradeSize = Number(data.tape_size);

                    if (isFirstLoad) {
                        document.querySelectorAll('.loading').forEach(el => {
                            el.classList.remove('loading');
                            el.classList.add('value');
                        });
                        isFirstLoad = false;
                    }

                    updateText("price", "$" + currentPrice.toLocaleString(undefined, {minimumFractionDigits: 2}));
                    updateText("trend", data.trend);
                    updateText("rsi", String(data.rsi));
                    updateText("signal", data.signal);
                    updateText("confidence", data.confidence + "%");
                    
                    if (data.fib) {
                        updateText("fib-tf", data.fib.timeframe || "--");
                        updateText("fib-trend", data.fib.trend || "--");
                        updateText("fib-direction", data.fib.direction || "--");

                        updateText("fib-0",
                            "$" + Number(data.fib.level_0).toLocaleString(undefined, {minimumFractionDigits: 2})
                        );

                        updateText("fib-236",
                            "$" + Number(data.fib.level_236).toLocaleString(undefined, {minimumFractionDigits: 2})
                        );

                        updateText("fib-382",
                            "$" + Number(data.fib.level_382).toLocaleString(undefined, {minimumFractionDigits: 2})
                        );

                        updateText("fib-50",
                            "$" + Number(data.fib.level_50).toLocaleString(undefined, {minimumFractionDigits: 2})
                        );

                        updateText("fib-618",
                            "$" + Number(data.fib.level_618).toLocaleString(undefined, {minimumFractionDigits: 2})
                        );

                        updateText("fib-786",
                            "$" + Number(data.fib.level_786).toLocaleString(undefined, {minimumFractionDigits: 2})
                        );

                        updateText("fib-100",
                            "$" + Number(data.fib.level_100).toLocaleString(undefined, {minimumFractionDigits: 2})
                        );
                    }

                    if(data.volume_profile) {
                        updateText("vp-vah", "$" + Number(data.volume_profile.vah).toLocaleString(undefined, {minimumFractionDigits: 2}));
                        updateText("vp-poc", "$" + Number(data.volume_profile.poc).toLocaleString(undefined, {minimumFractionDigits: 2}));
                        updateText("vp-val", "$" + Number(data.volume_profile.val).toLocaleString(undefined, {minimumFractionDigits: 2}));
                    }

                    if (data.order_blocks) {
                        updateText(
                            "ob-status",
                            data.order_blocks.status || "--"
                        );

                        updateText(
                            "ob-bullish",
                            data.order_blocks.bullish_low != null &&
                            data.order_blocks.bullish_high != null
                                ? "$" + Number(data.order_blocks.bullish_low).toLocaleString(undefined, {minimumFractionDigits: 2}) +
                                " → $" + Number(data.order_blocks.bullish_high).toLocaleString(undefined, {minimumFractionDigits: 2})
                                : "--"
                        );

                        updateText(
                            "ob-bearish",
                            data.order_blocks.bearish_low != null &&
                            data.order_blocks.bearish_high != null
                                ? "$" + Number(data.order_blocks.bearish_low).toLocaleString(undefined, {minimumFractionDigits: 2}) +
                                " → $" + Number(data.order_blocks.bearish_high).toLocaleString(undefined, {minimumFractionDigits: 2})
                                : "--"
                        );

                        updateText(
                            "ob-heatmap",
                            data.heatmap?.status === "LIVE"
                                ? "$" + Number(data.heatmap.hot_low).toLocaleString(undefined, {minimumFractionDigits: 2}) +
                                " → $" + Number(data.heatmap.hot_high).toLocaleString(undefined, {minimumFractionDigits: 2}) +
                                " | " + Number(data.heatmap.intensity).toFixed(1) + "%"
                                : "--"
                        );
                    }

                    if(data.tape_time) {
                        const rowsContainer = document.getElementById("tape-rows-container");
                        if (!rowsContainer) return;

                        const rowDiv = document.createElement("div");
                        rowDiv.className = "tape-row";

                        let directionClass = "neutral";

                        const tradeId = data.trade_id;
                        const makerSide = data.trade_side;
                       

                        if (
                            tradeId != null &&
                            tradeId !== lastProcessedTradeId
                        ) {
                            if (makerSide === "sell") {
                                // Maker sold -> aggressive buyer
                                directionClass = "bull";
                                totalBuyVolume += tradeSize;
                            } else if (makerSide === "buy") {
                                // Maker bought -> aggressive seller
                                directionClass = "bear";
                                totalSellVolume += tradeSize;
                            }

                            lastProcessedTradeId = tradeId;
                        }
                        lastRecordedPrice = currentPrice;

                        let totalVolume = totalBuyVolume + totalSellVolume;
                        if (totalVolume > 0) {
                            let buyPercent = Math.round((totalBuyVolume / totalVolume) * 100);
                            updateText("buy-sell-ratio", `${buyPercent}% / ${100 - buyPercent}%`);
                        }

                        recentTradeSizes.push(tradeSize);

                        if (recentTradeSizes.length > 100) {
                            recentTradeSizes.shift();
                        }

                        if (recentTradeSizes.length >= 20) {
                            const sortedSizes = [...recentTradeSizes].sort((a, b) => a - b);
                            const thresholdIndex = Math.floor(sortedSizes.length * 0.95);
                            const largeTradeThreshold = sortedSizes[thresholdIndex];

                            if (tradeSize >= largeTradeThreshold) {
                                rowDiv.classList.add("large-print");
                            }
                        }
                        rowDiv.classList.add(directionClass);

                        rowDiv.innerHTML = `
                            <div>${data.tape_time}</div>
                            <div style="text-align: right;">$${currentPrice.toLocaleString(undefined, {minimumFractionDigits: 2})}</div>
                            <div style="text-align: right;">${tradeSize.toFixed(4)}</div>
                        `;

                        rowsContainer.prepend(rowDiv);
                        if (rowsContainer.children.length > 50) {
                            rowsContainer.removeChild(rowsContainer.lastChild);
                        }
                    }
                } catch (err) {
                    console.error("Message handling error:", err);
                }
            };

            ws.onclose = function() {
                document.getElementById('status-banner').style.display = 'block';
                setTimeout(connectWebSocket, 2000);
            };

            ws.onerror = function() {
                ws.close();
            };
        }

        connectWebSocket();
    </script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
async def get_dashboard():
    return html_content

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            snapshot = market_data.snapshot()

            if snapshot.status != "LIVE":
                await websocket.send_json({
                    "feed_status": snapshot.status,
                    "price": None,
                    "signal": "WAIT",
                    "confidence": 0,
                    "trend": "UNKNOWN",
                    "rsi": None,
                    "error": snapshot.error,
                })

                await asyncio.sleep(1)
                continue

            live_price = snapshot.price
            trade_size = snapshot.trade_size or 0.0

            try:
                aggregator.add_tick(live_price, trade_size)
                recent_candles = aggregator.get_candles()
            except Exception as exc:
                await websocket.send_json({
                    "feed_status": "CANDLE_STALE",
                    "price": round(float(live_price), 2),
                    "signal": "WAIT",
                    "confidence": 0,
                    "trend": "UNKNOWN",
                    "rsi": None,
                    "error": f"Candle engine failed: {exc}",
                })

                await asyncio.sleep(1)
                continue
                
            price_buffer.append(live_price)
            if len(price_buffer) > 200: 
                price_buffer.pop(0)

            cp = price_buffer[-1]

            # 1. Real Coinbase 24H High / Low
            hp = snapshot.high_24h
            lp = snapshot.low_24h

            if hp is None or lp is None:
                await websocket.send_json({
                    "feed_status": "STALE",
                    "price": round(float(cp), 2),
                    "signal": "WAIT",
                    "confidence": 0,
                    "trend": "UNKNOWN",
                    "rsi": None,
                    "error": "24H high/low unavailable.",
                })

                await asyncio.sleep(1)
                continue

            # 2. Real math analysis from buffer
            candle_closes = aggregator.get_close_prices(
                include_current=True
            )

            sig_res = signal_engine.analyze(
                candle_closes
            )

            structure_res = structure_engine.analyze(
                recent_candles
            )

            order_blocks_res = order_block_engine.analyze(
                recent_candles
            )

            heatmap_res = heatmap_engine.analyze(
                recent_candles
            )

            heatmap_res = heatmap_engine.analyze(
                recent_candles
            )

            # 3. Real candle-derived Volume Profile
            vp_result = vp_engine.calculate(
                fib_candles_4h
            )

            vp_poc = vp_result.get("poc")
            vp_vah = vp_result.get("vah")
            vp_val = vp_result.get("val")

            fib_low = fib_structure_4h.swing_low
            fib_high = fib_structure_4h.swing_high

            if fib_structure_4h.trend == "BEARISH":
                fib_start = fib_high
                fib_end = fib_low
                fib_direction = "DOWN"

            elif fib_structure_4h.trend == "BULLISH":
                fib_start = fib_low
                fib_end = fib_high
                fib_direction = "UP"

            else:
                fib_start = fib_low
                fib_end = fib_high
                fib_direction = "NEUTRAL"

            payload = {
                "price": round(float(cp), 2),
                "signal": sig_res.signal,
                "confidence": sig_res.confidence,
                "trend": sig_res.trend,
                "rsi": sig_res.rsi,
                "fib": {
                    "timeframe": "4H",
                    "trend": fib_structure_4h.trend,
                    "direction": fib_direction,
                    "level_0": round(float(fib_start), 2),
                    "level_236": round(float(fib_start + ((fib_end - fib_start) * 0.236)), 2),
                    "level_382": round(float(fib_start + ((fib_end - fib_start) * 0.382)), 2),
                    "level_50": round(float(fib_start + ((fib_end - fib_start) * 0.5)), 2),
                    "level_618": round(float(fib_start + ((fib_end - fib_start) * 0.618)), 2),
                    "level_786": round(float(fib_start + ((fib_end - fib_start) * 0.786)), 2),
                    "level_100": round(float(fib_end), 2)
                },
                
                "volume_profile": {
                    "vah": vp_vah,
                    "poc": vp_poc,
                    "val": vp_val
                },  
                "heatmap": {
                    "status": heatmap_res.status,
                    "hot_low": heatmap_res.hot_low,
                    "hot_high": heatmap_res.hot_high,
                    "hot_price": heatmap_res.hot_price,
                    "intensity": heatmap_res.intensity,
                    "total_volume": heatmap_res.total_volume,
                },
                "order_blocks": {
                    "status": order_blocks_res.status,
                    "bullish_low": order_blocks_res.bullish_low,
                    "bullish_high": order_blocks_res.bullish_high,
                    "bearish_low": order_blocks_res.bearish_low,
                    "bearish_high": order_blocks_res.bearish_high,
                },
                "tape_time": datetime.datetime.now().strftime("%H:%M:%S"),
                "tape_size": trade_size,

                "trade_id": snapshot.trade_id,
                "trade_side": snapshot.trade_side,

                "structure": {
                    "trend": structure_res.trend,
                    "state": structure_res.structure,
                    "bos": structure_res.bos,
                    "choch": structure_res.choch,
                    "swing_high": structure_res.swing_high,
                    "swing_low": structure_res.swing_low,
                    "previous_swing_high":
                        structure_res.previous_swing_high,
                    "previous_swing_low":
                        structure_res.previous_swing_low,
                    "range_position":
                        structure_res.range_position,
                    "score": structure_res.score,
                },
            }
            await websocket.send_json(payload)
            await asyncio.sleep(1)
            
    except WebSocketDisconnect:
        pass
    except Exception as e:
        print(f"Dashboard error: {e}")

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)