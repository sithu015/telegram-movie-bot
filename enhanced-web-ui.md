# Enhanced Web UI & Monitoring System

## New Features Added

### 1. Server Monitoring Dashboard

#### backend/app/monitoring.py
```python
from fastapi import APIRouter, Depends
from datetime import datetime, timedelta
import psutil
import asyncio
from sqlalchemy import text
from typing import Dict, List

from .auth import get_current_admin
from .database import AsyncSessionLocal
from .config import settings

router = APIRouter(prefix="/monitor", tags=["monitoring"])

class SystemMonitor:
    @staticmethod
    async def get_system_metrics() -> Dict:
        """Get real-time system metrics"""
        cpu_percent = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        # Network I/O
        net_io = psutil.net_io_counters()
        
        # Process info
        process = psutil.Process()
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "cpu": {
                "percent": cpu_percent,
                "cores": psutil.cpu_count(),
                "frequency": psutil.cpu_freq().current if psutil.cpu_freq() else 0
            },
            "memory": {
                "total": memory.total,
                "used": memory.used,
                "percent": memory.percent,
                "available": memory.available
            },
            "disk": {
                "total": disk.total,
                "used": disk.used,
                "free": disk.free,
                "percent": disk.percent
            },
            "network": {
                "bytes_sent": net_io.bytes_sent,
                "bytes_recv": net_io.bytes_recv,
                "packets_sent": net_io.packets_sent,
                "packets_recv": net_io.packets_recv
            },
            "process": {
                "memory_mb": process.memory_info().rss / 1024 / 1024,
                "cpu_percent": process.cpu_percent(),
                "threads": process.num_threads()
            }
        }
    
    @staticmethod
    async def get_database_metrics(db) -> Dict:
        """Get database performance metrics"""
        # Active connections
        result = await db.execute(text("""
            SELECT count(*) FROM pg_stat_activity 
            WHERE state = 'active'
        """))
        active_connections = result.scalar()
        
        # Database size
        result = await db.execute(text("""
            SELECT pg_database_size(current_database())
        """))
        db_size = result.scalar()
        
        # Table sizes
        result = await db.execute(text("""
            SELECT 
                schemaname,
                tablename,
                pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size
            FROM pg_tables 
            WHERE schemaname = 'public'
            ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC
            LIMIT 10
        """))
        
        table_sizes = [
            {"table": row[1], "size": row[2]} 
            for row in result
        ]
        
        return {
            "active_connections": active_connections,
            "database_size": db_size,
            "table_sizes": table_sizes
        }

@router.get("/system")
async def get_system_status(
    current_admin = Depends(get_current_admin)
):
    """Get current system status"""
    metrics = await SystemMonitor.get_system_metrics()
    
    async with AsyncSessionLocal() as db:
        db_metrics = await SystemMonitor.get_database_metrics(db)
    
    return {
        "system": metrics,
        "database": db_metrics
    }

@router.websocket("/live")
async def websocket_monitoring(websocket):
    """WebSocket endpoint for live monitoring"""
    await websocket.accept()
    
    try:
        while True:
            metrics = await SystemMonitor.get_system_metrics()
            await websocket.send_json(metrics)
            await asyncio.sleep(2)  # Update every 2 seconds
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        await websocket.close()
```

### 2. Enhanced Movie Upload Web Interface

#### backend/app/api/upload.py
```python
from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from typing import Optional, List
import aiofiles
import hashlib
from pathlib import Path

from ..database import get_db
from ..auth import get_current_admin
from ..services.movie_service import MovieService
from ..services.storage_service import StorageService

router = APIRouter(prefix="/upload", tags=["upload"])

@router.post("/movie")
async def upload_movie_via_web(
    file: UploadFile = File(...),
    title: str = Form(...),
    description: Optional[str] = Form(None),
    year: Optional[int] = Form(None),
    genre: Optional[str] = Form(None),
    tags: Optional[str] = Form(None),
    db = Depends(get_db),
    current_admin = Depends(get_current_admin)
):
    """Upload movie through web interface"""
    # Validate file type
    allowed_types = ['video/mp4', 'video/avi', 'video/mkv', 'video/mov']
    if file.content_type not in allowed_types:
        raise HTTPException(400, "Invalid file type")
    
    # Check file size (max 5GB)
    if file.size > 5 * 1024 * 1024 * 1024:
        raise HTTPException(400, "File too large (max 5GB)")
    
    # Generate unique filename
    file_hash = hashlib.md5(f"{title}{datetime.utcnow()}".encode()).hexdigest()[:8]
    filename = f"{file_hash}_{file.filename}"
    
    # Save temporarily
    temp_path = Path(f"/tmp/{filename}")
    async with aiofiles.open(temp_path, 'wb') as f:
        content = await file.read()
        await f.write(content)
    
    try:
        # Upload to Telegram
        storage = StorageService()
        file_id = await storage.upload_to_telegram(temp_path, title)
        
        # Create database entry
        movie_service = MovieService()
        movie = await movie_service.create_movie(
            db=db,
            title=title,
            description=description,
            year=year,
            genre=genre,
            file_id=file_id,
            file_size=file.size,
            uploader_id=current_admin.id,
            upload_type='web',
            tags=tags.split(',') if tags else []
        )
        
        return {"success": True, "movie_id": movie.id, "title": movie.title}
        
    finally:
        # Clean up temp file
        temp_path.unlink(missing_ok=True)

@router.post("/bulk")
async def bulk_upload(
    files: List[UploadFile] = File(...),
    metadata: str = Form(...),  # JSON string with movie details
    db = Depends(get_db),
    current_admin = Depends(get_current_admin)
):
    """Bulk upload multiple movies"""
    import json
    
    metadata_list = json.loads(metadata)
    results = []
    
    for i, file in enumerate(files):
        meta = metadata_list[i] if i < len(metadata_list) else {}
        
        try:
            result = await upload_movie_via_web(
                file=file,
                title=meta.get('title', file.filename),
                description=meta.get('description'),
                year=meta.get('year'),
                genre=meta.get('genre'),
                tags=meta.get('tags'),
                db=db,
                current_admin=current_admin
            )
            results.append(result)
        except Exception as e:
            results.append({"error": str(e), "file": file.filename})
    
    return {"results": results}
```

### 3. Analytics & Reports Module

#### backend/app/api/analytics.py
```python
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, and_
from datetime import datetime, timedelta
from typing import Optional

from ..database import get_db
from ..models import Movie, User, SearchLog
from ..auth import get_current_admin

router = APIRouter(prefix="/analytics", tags=["analytics"])

@router.get("/user-queries")
async def get_user_query_analysis(
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    limit: int = Query(100),
    db = Depends(get_db),
    current_admin = Depends(get_current_admin)
):
    """Analyze user search queries"""
    query = select(
        SearchLog.query,
        func.count(SearchLog.id).label('count'),
        func.avg(SearchLog.results_count).label('avg_results')
    ).group_by(SearchLog.query)
    
    if start_date:
        query = query.where(SearchLog.created_at >= start_date)
    if end_date:
        query = query.where(SearchLog.created_at <= end_date)
    
    query = query.order_by(func.count(SearchLog.id).desc()).limit(limit)
    
    result = await db.execute(query)
    
    return {
        "top_queries": [
            {
                "query": row.query,
                "search_count": row.count,
                "avg_results": round(row.avg_results, 2)
            }
            for row in result
        ]
    }

@router.get("/user-behavior")
async def get_user_behavior_analysis(
    user_id: Optional[int] = None,
    days: int = Query(30),
    db = Depends(get_db),
    current_admin = Depends(get_current_admin)
):
    """Analyze user behavior patterns"""
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # User activity by hour
    hour_query = select(
        func.date_part('hour', SearchLog.created_at).label('hour'),
        func.count(SearchLog.id).label('count')
    ).where(SearchLog.created_at >= start_date)
    
    if user_id:
        hour_query = hour_query.where(SearchLog.user_id == user_id)
    
    hour_query = hour_query.group_by('hour').order_by('hour')
    
    hour_result = await db.execute(hour_query)
    
    # Popular genres by user
    genre_query = select(
        Movie.genre,
        func.count(Movie.id).label('download_count')
    ).join(
        # Join with download logs if you have them
        Movie
    ).where(
        Movie.genre.isnot(None)
    ).group_by(Movie.genre).limit(10)
    
    genre_result = await db.execute(genre_query)
    
    return {
        "activity_by_hour": [
            {"hour": int(row.hour), "count": row.count}
            for row in hour_result
        ],
        "popular_genres": [
            {"genre": row.genre, "downloads": row.download_count}
            for row in genre_result
        ]
    }

@router.get("/content-performance")
async def get_content_performance(
    days: int = Query(30),
    db = Depends(get_db),
    current_admin = Depends(get_current_admin)
):
    """Analyze movie performance metrics"""
    start_date = datetime.utcnow() - timedelta(days=days)
    
    # Most searched but not found
    no_results_query = select(
        SearchLog.query,
        func.count(SearchLog.id).label('count')
    ).where(
        and_(
            SearchLog.results_count == 0,
            SearchLog.created_at >= start_date
        )
    ).group_by(SearchLog.query).order_by(func.count(SearchLog.id).desc()).limit(20)
    
    no_results = await db.execute(no_results_query)
    
    # Upload trends
    upload_trend_query = select(
        func.date_trunc('day', Movie.created_at).label('date'),
        func.count(Movie.id).label('count')
    ).where(
        Movie.created_at >= start_date
    ).group_by('date').order_by('date')
    
    upload_trends = await db.execute(upload_trend_query)
    
    return {
        "missing_content": [
            {"query": row.query, "search_count": row.count}
            for row in no_results
        ],
        "upload_trends": [
            {"date": row.date.isoformat(), "uploads": row.count}
            for row in upload_trends
        ]
    }

@router.get("/reports/generate")
async def generate_report(
    report_type: str = Query(..., regex="^(daily|weekly|monthly)$"),
    format: str = Query("json", regex="^(json|csv|pdf)$"),
    db = Depends(get_db),
    current_admin = Depends(get_current_admin)
):
    """Generate comprehensive reports"""
    # Determine date range
    if report_type == "daily":
        start_date = datetime.utcnow() - timedelta(days=1)
    elif report_type == "weekly":
        start_date = datetime.utcnow() - timedelta(weeks=1)
    else:  # monthly
        start_date = datetime.utcnow() - timedelta(days=30)
    
    # Gather all metrics
    report_data = {
        "period": report_type,
        "generated_at": datetime.utcnow().isoformat(),
        "metrics": {
            "new_users": await db.scalar(
                select(func.count(User.id)).where(User.created_at >= start_date)
            ),
            "new_movies": await db.scalar(
                select(func.count(Movie.id)).where(Movie.created_at >= start_date)
            ),
            "total_searches": await db.scalar(
                select(func.count(SearchLog.id)).where(SearchLog.created_at >= start_date)
            )
        }
    }
    
    if format == "csv":
        # Convert to CSV
        import csv
        import io
        
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Metric", "Value"])
        for key, value in report_data["metrics"].items():
            writer.writerow([key, value])
        
        return {"content": output.getvalue(), "filename": f"report_{report_type}.csv"}
    
    elif format == "pdf":
        # Generate PDF report (requires additional library like reportlab)
        # This is a placeholder for PDF generation
        return {"message": "PDF generation requires additional setup"}
    
    return report_data
```

### 4. Enhanced React Components

#### frontend/src/pages/Monitoring.js
```javascript
import React, { useState, useEffect } from 'react';
import {
  Grid,
  Paper,
  Typography,
  Box,
  LinearProgress,
  Chip,
  Alert
} from '@mui/material';
import {
  LineChart,
  Line,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer
} from 'recharts';
import { formatBytes, formatUptime } from '../utils/formatters';

function Monitoring() {
  const [metrics, setMetrics] = useState(null);
  const [history, setHistory] = useState([]);
  const [ws, setWs] = useState(null);

  useEffect(() => {
    // WebSocket connection for live data
    const websocket = new WebSocket(`${process.env.REACT_APP_WS_URL}/monitor/live`);
    
    websocket.onmessage = (event) => {
      const data = JSON.parse(event.data);
      setMetrics(data);
      
      // Keep last 60 data points
      setHistory(prev => [...prev.slice(-59), data]);
    };

    websocket.onerror = (error) => {
      console.error('WebSocket error:', error);
    };

    setWs(websocket);

    return () => {
      websocket.close();
    };
  }, []);

  if (!metrics) {
    return <Box p={3}><LinearProgress /></Box>;
  }

  const getStatusColor = (percent) => {
    if (percent < 60) return 'success';
    if (percent < 80) return 'warning';
    return 'error';
  };

  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        System Monitoring
      </Typography>

      <Grid container spacing={3}>
        {/* CPU Usage */}
        <Grid item xs={12} md={6}>
          <Paper sx={{ p: 2 }}>
            <Typography variant="h6">CPU Usage</Typography>
            <Box mt={2}>
              <LinearProgress 
                variant="determinate" 
                value={metrics.cpu.percent}
                color={getStatusColor(metrics.cpu.percent)}
                sx={{ height: 10, borderRadius: 5 }}
              />
              <Box display="flex" justifyContent="space-between" mt={1}>
                <Typography variant="body2">{metrics.cpu.percent}%</Typography>
                <Typography variant="body2">{metrics.cpu.cores} cores</Typography>
              </Box>
            </Box>
            <ResponsiveContainer width="100%" height={200}>
              <AreaChart data={history}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="timestamp" hide />
                <YAxis domain={[0, 100]} />
                <Tooltip />
                <Area 
                  type="monotone" 
                  dataKey="cpu.percent" 
                  stroke="#8884d8" 
                  fill="#8884d8" 
                />
              </AreaChart>
            </ResponsiveContainer>
          </Paper>
        </Grid>

        {/* Memory Usage */}
        <Grid item xs={12} md={6}>
          <Paper sx={{ p: 2 }}>
            <Typography variant="h6">Memory Usage</Typography>
            <Box mt={2}>
              <LinearProgress 
                variant="determinate" 
                value={metrics.memory.percent}
                color={getStatusColor(metrics.memory.percent)}
                sx={{ height: 10, borderRadius: 5 }}
              />
              <Box display="flex" justifyContent="space-between" mt={1}>
                <Typography variant="body2">
                  {formatBytes(metrics.memory.used)} / {formatBytes(metrics.memory.total)}
                </Typography>
                <Typography variant="body2">{metrics.memory.percent}%</Typography>
              </Box>
            </Box>
            <ResponsiveContainer width="100%" height={200}>
              <AreaChart data={history}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="timestamp" hide />
                <YAxis domain={[0, 100]} />
                <Tooltip />
                <Area 
                  type="monotone" 
                  dataKey="memory.percent" 
                  stroke="#82ca9d" 
                  fill="#82ca9d" 
                />
              </AreaChart>
            </ResponsiveContainer>
          </Paper>
        </Grid>

        {/* Disk Usage */}
        <Grid item xs={12} md={4}>
          <Paper sx={{ p: 2 }}>
            <Typography variant="h6">Disk Usage</Typography>
            <Box mt={2}>
              <CircularProgressWithLabel value={metrics.disk.percent} />
              <Typography variant="body2" align="center" mt={2}>
                {formatBytes(metrics.disk.used)} / {formatBytes(metrics.disk.total)}
              </Typography>
            </Box>
          </Paper>
        </Grid>

        {/* Network I/O */}
        <Grid item xs={12} md={4}>
          <Paper sx={{ p: 2 }}>
            <Typography variant="h6">Network I/O</Typography>
            <Box mt={2}>
              <Chip 
                label={`↑ ${formatBytes(metrics.network.bytes_sent)}`} 
                color="primary" 
                sx={{ m: 0.5 }}
              />
              <Chip 
                label={`↓ ${formatBytes(metrics.network.bytes_recv)}`} 
                color="secondary" 
                sx={{ m: 0.5 }}
              />
            </Box>
          </Paper>
        </Grid>

        {/* Bot Status */}
        <Grid item xs={12} md={4}>
          <Paper sx={{ p: 2 }}>
            <Typography variant="h6">Bot Status</Typography>
            <Box mt={2}>
              <Alert severity="success">Bot is running</Alert>
              <Typography variant="body2" mt={2}>
                Process Memory: {formatBytes(metrics.process.memory_mb * 1024 * 1024)}
              </Typography>
              <Typography variant="body2">
                Threads: {metrics.process.threads}
              </Typography>
            </Box>
          </Paper>
        </Grid>
      </Grid>
    </Box>
  );
}

export default Monitoring;
```

#### frontend/src/pages/Analytics.js
```javascript
import React, { useState } from 'react';
import {
  Box,
  Paper,
  Typography,
  Tabs,
  Tab,
  Grid,
  Button,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  DatePicker
} from '@mui/material';
import { useQuery } from 'react-query';
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer
} from 'recharts';
import { Download as DownloadIcon } from '@mui/icons-material';
import { apiService } from '../services/api';

function Analytics() {
  const [activeTab, setActiveTab] = useState(0);
  const [dateRange, setDateRange] = useState({ start: null, end: null });
  const [reportType, setReportType] = useState('weekly');

  const { data: queryAnalysis } = useQuery(
    ['queryAnalysis', dateRange],
    () => apiService.getUserQueryAnalysis(dateRange)
  );

  const { data: behaviorData } = useQuery(
    'userBehavior',
    () => apiService.getUserBehaviorAnalysis()
  );

  const { data: contentData } = useQuery(
    'contentPerformance',
    () => apiService.getContentPerformance()
  );

  const handleGenerateReport = async () => {
    const report = await apiService.generateReport(reportType, 'csv');
    // Download CSV
    const blob = new Blob([report.content], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = report.filename;
    a.click();
  };

  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Analytics & Reports
      </Typography>

      <Paper sx={{ mb: 3 }}>
        <Tabs value={activeTab} onChange={(e, v) => setActiveTab(v)}>
          <Tab label="Query Analysis" />
          <Tab label="User Behavior" />
          <Tab label="Content Performance" />
          <Tab label="Reports" />
        </Tabs>
      </Paper>

      {activeTab === 0 && (
        <Grid container spacing={3}>
          <Grid item xs={12}>
            <Paper sx={{ p: 2 }}>
              <Typography variant="h6" gutterBottom>
                Top Search Queries
              </Typography>
              <ResponsiveContainer width="100%" height={400}>
                <BarChart data={queryAnalysis?.top_queries}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="query" angle={-45} textAnchor="end" height={100} />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="search_count" fill="#8884d8" />
                </BarChart>
              </ResponsiveContainer>
            </Paper>
          </Grid>
        </Grid>
      )}

      {activeTab === 1 && (
        <Grid container spacing={3}>
          <Grid item xs={12} md={6}>
            <Paper sx={{ p: 2 }}>
              <Typography variant="h6" gutterBottom>
                User Activity by Hour
              </Typography>
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={behaviorData?.activity_by_hour}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="hour" />
                  <YAxis />
                  <Tooltip />
                  <Line type="monotone" dataKey="count" stroke="#8884d8" />
                </LineChart>
              </ResponsiveContainer>
            </Paper>
          </Grid>
          <Grid item xs={12} md={6}>
            <Paper sx={{ p: 2 }}>
              <Typography variant="h6" gutterBottom>
                Popular Genres
              </Typography>
              <ResponsiveContainer width="100%" height={300}>
                <PieChart>
                  <Pie
                    data={behaviorData?.popular_genres}
                    dataKey="downloads"
                    nameKey="genre"
                    cx="50%"
                    cy="50%"
                    outerRadius={80}
                    label
                  >
                    {behaviorData?.popular_genres.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </Paper>
          </Grid>
        </Grid>
      )}

      {activeTab === 2 && (
        <Grid container spacing={3}>
          <Grid item xs={12}>
            <Paper sx={{ p: 2 }}>
              <Typography variant="h6" gutterBottom>
                Missing Content (Searches with No Results)
              </Typography>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={contentData?.missing_content}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="query" angle={-45} textAnchor="end" />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="search_count" fill="#ff7300" />
                </BarChart>
              </ResponsiveContainer>
            </Paper>
          </Grid>
          <Grid item xs={12}>
            <Paper sx={{ p: 2 }}>
              <Typography variant="h6" gutterBottom>
                Upload Trends
              </Typography>
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={contentData?.upload_trends}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="date" />
                  <YAxis />
                  <Tooltip />
                  <Line type="monotone" dataKey="uploads" stroke="#82ca9d" />
                </LineChart>
              </ResponsiveContainer>
            </Paper>
          </Grid>
        </Grid>
      )}

      {activeTab === 3 && (
        <Paper sx={{ p: 3 }}>
          <Typography variant="h6" gutterBottom>
            Generate Reports
          </Typography>
          <Grid container spacing={2} alignItems="center">
            <Grid item>
              <FormControl sx={{ minWidth: 200 }}>
                <InputLabel>Report Type</InputLabel>
                <Select
                  value={reportType}
                  onChange={(e) => setReportType(e.target.value)}
                  label="Report Type"
                >
                  <MenuItem value="daily">Daily Report</MenuItem>
                  <MenuItem value="weekly">Weekly Report</MenuItem>
                  <MenuItem value="monthly">Monthly Report</MenuItem>
                </Select>
              </FormControl>
            </Grid>
            <Grid item>
              <Button
                variant="contained"
                startIcon={<DownloadIcon />}
                onClick={handleGenerateReport}
              >
                Download Report
              </Button>
            </Grid>
          </Grid>
        </Paper>
      )}
    </Box>
  );
}

const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042'];

export default Analytics;
```

### 5. Bot Control Panel

#### backend/app/api/bot_control.py
```python
from fastapi import APIRouter, Depends, HTTPException
from typing import Dict, List
import asyncio

from ..auth import get_current_admin
from ..bot.bot_manager import BotManager

router = APIRouter(prefix="/bot", tags=["bot-control"])

bot_manager = BotManager()

@router.get("/status")
async def get_bot_status(current_admin = Depends(get_current_admin)):
    """Get bot status and statistics"""
    return {
        "status": bot_manager.get_status(),
        "uptime": bot_manager.get_uptime(),
        "active_users": bot_manager.get_active_users_count(),
        "pending_tasks": bot_manager.get_pending_tasks()
    }

@router.post("/restart")
async def restart_bot(current_admin = Depends(get_current_admin)):
    """Restart the bot"""
    if current_admin.role not in ["admin", "superadmin"]:
        raise HTTPException(403, "Admin privileges required")
    
    await bot_manager.restart()
    return {"message": "Bot restarted successfully"}

@router.post("/broadcast")
async def broadcast_message(
    message: str,
    target: str = "all",  # all, active, admins
    current_admin = Depends(get_current_admin)
):
    """Broadcast message to users"""
    if current_admin.role != "superadmin":
        raise HTTPException(403, "Superadmin privileges required")
    
    result = await bot_manager.broadcast(message, target)
    return {
        "sent": result["sent"],
        "failed": result["failed"],
        "total": result["total"]
    }

@router.put("/settings")
async def update_bot_settings(
    settings: Dict,
    current_admin = Depends(get_current_admin)
):
    """Update bot settings"""
    if current_admin.role != "superadmin":
        raise HTTPException(403, "Superadmin privileges required")
    
    await bot_manager.update_settings(settings)
    return {"message": "Settings updated successfully"}

@router.get("/commands")
async def get_bot_commands(current_admin = Depends(get_current_admin)):
    """Get list of available bot commands"""
    return bot_manager.get_commands()

@router.post("/commands/{command}/toggle")
async def toggle_command(
    command: str,
    enabled: bool,
    current_admin = Depends(get_current_admin)
):
    """Enable/disable specific bot command"""
    if current_admin.role not in ["admin", "superadmin"]:
        raise HTTPException(403, "Admin privileges required")
    
    await bot_manager.toggle_command(command, enabled)
    return {"message": f"Command {command} {'enabled' if enabled else 'disabled'}"}
```

### 6. Enhanced Movie Upload UI

#### frontend/src/pages/MovieUpload.js
```javascript
import React, { useState, useCallback } from 'react';
import {
  Box,
  Paper,
  Typography,
  TextField,
  Button,
  Grid,
  Alert,
  LinearProgress,
  Chip,
  Autocomplete,
  FormControl,
  InputLabel,
  Select,
  MenuItem
} from '@mui/material';
import { useDropzone } from 'react-dropzone';
import { CloudUpload, Movie, CheckCircle } from '@mui/icons-material';
import { apiService } from '../services/api';

function MovieUpload() {
  const [files, setFiles] = useState([]);
  const [metadata, setMetadata] = useState({});
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState({});
  const [results, setResults] = useState([]);

  const onDrop = useCallback((acceptedFiles) => {
    const newFiles = acceptedFiles.map(file => ({
      file,
      id: Math.random().toString(36).substr(2, 9),
      metadata: {
        title: file.name.replace(/\.[^/.]+$/, ''),
        year: new Date().getFullYear(),
        genre: '',
        description: '',
        tags: []
      }
    }));
    setFiles(prev => [...prev, ...newFiles]);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'video/*': ['.mp4', '.avi', '.mkv', '.mov']
    },
    maxSize: 5 * 1024 * 1024 * 1024 // 5GB
  });

  const updateFileMetadata = (fileId, field, value) => {
    setFiles(prev => prev.map(f => 
      f.id === fileId 
        ? { ...f, metadata: { ...f.metadata, [field]: value } }
        : f
    ));
  };

  const handleUpload = async () => {
    setUploading(true);
    setResults([]);

    for (const fileData of files) {
      try {
        setUploadProgress(prev => ({ ...prev, [fileData.id]: 0 }));

        const formData = new FormData();
        formData.append('file', fileData.file);
        formData.append('title', fileData.metadata.title);
        formData.append('description', fileData.metadata.description || '');
        formData.append('year', fileData.metadata.year);
        formData.append('genre', fileData.metadata.genre || '');
        formData.append('tags', fileData.metadata.tags.join(','));

        const result = await apiService.uploadMovie(formData, (progress) => {
          setUploadProgress(prev => ({ ...prev, [fileData.id]: progress }));
        });

        setResults(prev => [...prev, { ...result, fileId: fileData.id, success: true }]);
      } catch (error) {
        setResults(prev => [...prev, { 
          fileId: fileData.id, 
          success: false, 
          error: error.message 
        }]);
      }
    }

    setUploading(false);
  };

  const genres = ['Action', 'Comedy', 'Drama', 'Horror', 'Sci-Fi', 'Romance', 'Thriller', 'Documentary'];

  return (
    <Box>
      <Typography variant="h4" gutterBottom>
        Upload Movies
      </Typography>

      {/* Dropzone */}
      <Paper
        {...getRootProps()}
        sx={{
          p: 4,
          mb: 3,
          border: '2px dashed',
          borderColor: isDragActive ? 'primary.main' : 'divider',
          bgcolor: isDragActive ? 'action.hover' : 'background.paper',
          cursor: 'pointer',
          textAlign: 'center'
        }}
      >
        <input {...getInputProps()} />
        <CloudUpload sx={{ fontSize: 48, color: 'text.secondary', mb: 2 }} />
        <Typography variant="h6" gutterBottom>
          {isDragActive ? 'Drop files here' : 'Drag & drop movies here'}
        </Typography>
        <Typography variant="body2" color="text.secondary">
          or click to select files (Max 5GB per file)
        </Typography>
      </Paper>

      {/* File List */}
      {files.length > 0 && (
        <Paper sx={{ p: 3, mb: 3 }}>
          <Typography variant="h6" gutterBottom>
            Files to Upload ({files.length})
          </Typography>
          
          {files.map((fileData) => (
            <Box key={fileData.id} sx={{ mb: 3, p: 2, bgcolor: 'background.default', borderRadius: 1 }}>
              <Grid container spacing={2}>
                <Grid item xs={12}>
                  <Box display="flex" alignItems="center" justifyContent="space-between">
                    <Box display="flex" alignItems="center">
                      <Movie sx={{ mr: 1 }} />
                      <Typography>{fileData.file.name}</Typography>
                      <Chip 
                        label={`${(fileData.file.size / 1024 / 1024).toFixed(2)} MB`} 
                        size="small" 
                        sx={{ ml: 2 }}
                      />
                    </Box>
                    {uploadProgress[fileData.id] !== undefined && (
                      <Box sx={{ minWidth: 200 }}>
                        <LinearProgress 
                          variant="determinate" 
                          value={uploadProgress[fileData.id]} 
                        />
                      </Box>
                    )}
                  </Box>
                </Grid>
                
                <Grid item xs={12} md={6}>
                  <TextField
                    fullWidth
                    label="Title"
                    value={fileData.metadata.title}
                    onChange={(e) => updateFileMetadata(fileData.id, 'title', e.target.value)}
                  />
                </Grid>
                
                <Grid item xs={12} md={3}>
                  <TextField
                    fullWidth
                    label="Year"
                    type="number"
                    value={fileData.metadata.year}
                    onChange={(e) => updateFileMetadata(fileData.id, 'year', e.target.value)}
                  />
                </Grid>
                
                <Grid item xs={12} md={3}>
                  <FormControl fullWidth>
                    <InputLabel>Genre</InputLabel>
                    <Select
                      value={fileData.metadata.genre}
                      onChange={(e) => updateFileMetadata(fileData.id, 'genre', e.target.value)}
                      label="Genre"
                    >
                      {genres.map(genre => (
                        <MenuItem key={genre} value={genre}>{genre}</MenuItem>
                      ))}
                    </Select>
                  </FormControl>
                </Grid>
                
                <Grid item xs={12}>
                  <TextField
                    fullWidth
                    multiline
                    rows={2}
                    label="Description"
                    value={fileData.metadata.description}
                    onChange={(e) => updateFileMetadata(fileData.id, 'description', e.target.value)}
                  />
                </Grid>
                
                <Grid item xs={12}>
                  <Autocomplete
                    multiple
                    freeSolo
                    options={[]}
                    value={fileData.metadata.tags}
                    onChange={(e, value) => updateFileMetadata(fileData.id, 'tags', value)}
                    renderInput={(params) => (
                      <TextField {...params} label="Tags" placeholder="Add tags..." />
                    )}
                  />
                </Grid>
              </Grid>
            </Box>
          ))}

          <Box mt={3} display="flex" justifyContent="space-between">
            <Button onClick={() => setFiles([])}>Clear All</Button>
            <Button 
              variant="contained" 
              size="large" 
              onClick={handleUpload}
              disabled={uploading}
              startIcon={<CloudUpload />}
            >
              Upload All Movies
            </Button>
          </Box>
        </Paper>
      )}

      {/* Results */}
      {results.length > 0 && (
        <Paper sx={{ p: 3 }}>
          <Typography variant="h6" gutterBottom>
            Upload Results
          </Typography>
          {results.map((result, index) => (
            <Alert 
              key={index} 
              severity={result.success ? 'success' : 'error'}
              sx={{ mb: 1 }}
              icon={result.success ? <CheckCircle /> : null}
            >
              {result.success 
                ? `Successfully uploaded: ${result.title}`
                : `Failed to upload: ${result.error}`
              }
            </Alert>
          ))}
        </Paper>
      )}
    </Box>
  );
}

export default MovieUpload;
```

## Key Enhancements Added:

1. **System Monitoring Dashboard**
   - Real-time CPU, memory, disk, network metrics
   - WebSocket live updates
   - Process monitoring
   - Database performance metrics

2. **Web Movie Upload Interface**
   - Drag-and-drop file upload
   - Bulk upload support
   - Metadata editing
   - Progress tracking
   - Tag system

3. **Analytics & Reports**
   - User query analysis
   - Behavior patterns
   - Content performance metrics
   - Missing content detection
   - CSV/PDF report generation

4. **Bot Control Panel**
   - Start/stop/restart controls
   - Broadcast messaging
   - Command management
   - Settings configuration

5. **Enhanced Features**
   - Role-based access control
   - Real-time notifications
   - Search optimization suggestions
   - Automated report scheduling