#!/usr/bin/env python3
"""
Benchmark & Load Test Script — Recibos CLEBC
Ejecuta: python scripts/benchmark.py [--url URL] [--users USERS] [--duration SECONDS]
"""

import argparse
import asyncio
import json
import random
import statistics
import time
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional

import httpx
from rich.console import Console
from rich.live import Live
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.table import Table
from rich.panel import Panel

console = Console()


@dataclass
class BenchmarkResult:
    """Resultados de un endpoint individual."""
    endpoint: str
    method: str
    total_requests: int = 0
    successful: int = 0
    failed: int = 0
    latencies: list[float] = field(default_factory=list)
    errors: dict[str, int] = field(default_factory=dict)
    status_codes: dict[int, int] = field(default_factory=dict)
    
    @property
    def error_rate(self) -> float:
        return self.failed / self.total_requests if self.total_requests > 0 else 0
    
    @property
    def throughput(self) -> float:
        return self.total_requests / (sum(self.latencies) if self.latencies else 1)
    
    def percentile(self, p: float) -> float:
        if not self.latencies:
            return 0
        sorted_lat = sorted(self.latencies)
        idx = int(len(sorted_lat) * p / 100)
        return sorted_lat[min(idx, len(sorted_lat) - 1)]
    
    def summary(self) -> dict:
        return {
            "endpoint": self.endpoint,
            "method": self.method,
            "total_requests": self.total_requests,
            "successful": self.successful,
            "failed": self.failed,
            "error_rate_pct": round(self.error_rate * 100, 2),
            "throughput_rps": round(self.throughput, 2),
            "latency_ms": {
                "p50": round(self.percentile(50) * 1000, 2),
                "p90": round(self.percentile(90) * 1000, 2),
                "p95": round(self.percentile(95) * 1000, 2),
                "p99": round(self.percentile(99) * 1000, 2),
                "avg": round(statistics.mean(self.latencies) * 1000, 2) if self.latencies else 0,
                "max": round(max(self.latencies) * 1000, 2) if self.latencies else 0,
            },
            "status_codes": self.status_codes,
            "top_errors": dict(sorted(self.errors.items(), key=lambda x: -x[1])[:5]),
        }


@dataclass
class LoadTestConfig:
    base_url: str = "http://localhost:8000"
    max_users: int = 100
    ramp_up_seconds: int = 60
    sustained_seconds: int = 300
    spike_users: int = 200
    spike_seconds: int = 30
    warmup_seconds: int = 10
    
    # Credenciales de test
    admin_email: str = "admin@clebc.gob.ve"
    admin_password: str = "Admin123!"
    empleado_email: str = "empleado@clebc.gob.ve"
    empleado_password: str = "Empleado123!"


class LoadTester:
    """Ejecutor de load test con métricas en tiempo real."""
    
    def __init__(self, config: LoadTestConfig):
        self.config = config
        self.results: dict[str, BenchmarkResult] = {}
        self.tokens: dict[str, str] = {}
        self.active_users = 0
        self._stop = False
        
    async def login(self, client: httpx.AsyncClient, email: str, password: str) -> Optional[str]:
        """Login y retorna access token."""
        try:
            resp = await client.post(
                f"{self.config.base_url}/api/v1/auth/login",
                data={"username": email, "password": password},
                timeout=10
            )
            if resp.status_code == 200:
                data = resp.json()
                if data.get("requires_2fa"):
                    # Para test, asumimos 2FA deshabilitado o usamos backup code
                    console.print("[yellow]2FA requerido para login de test[/yellow]")
                    return None
                return data["access_token"]
        except Exception as e:
            console.print(f"[red]Login error: {e}[/red]")
        return None
    
    async def setup_tokens(self):
        """Pre-autenticar usuarios de test."""
        async with httpx.AsyncClient(timeout=10) as client:
            admin_token = await self.login(client, self.config.admin_email, self.config.admin_password)
            emp_token = await self.login(client, self.config.empleado_email, self.config.empleado_password)
            
            if admin_token:
                self.tokens["admin"] = admin_token
                console.print("[green]✓ Admin token obtained[/green]")
            if emp_token:
                self.tokens["empleado"] = emp_token
                console.print("[green]✓ Empleado token obtained[/green]")
    
    def get_headers(self, role: str = "admin") -> dict:
        token = self.tokens.get(role)
        if not token:
            return {}
        return {"Authorization": f"Bearer {token}"}
    
    async def make_request(
        self,
        client: httpx.AsyncClient,
        method: str,
        endpoint: str,
        role: str = "admin",
        **kwargs
    ) -> tuple[float, int, Optional[str]]:
        """Ejecuta request y retorna (latency_ms, status_code, error)."""
        url = f"{self.config.base_url}{endpoint}"
        headers = self.get_headers(role)
        headers.update(kwargs.pop("headers", {}))
        
        start = time.perf_counter()
        try:
            resp = await client.request(method, url, headers=headers, timeout=30, **kwargs)
            latency = time.perf_counter() - start
            return latency, resp.status_code, None
        except httpx.TimeoutException:
            latency = time.perf_counter() - start
            return latency, 0, "timeout"
        except Exception as e:
            latency = time.perf_counter() - start
            return latency, 0, str(e)
    
    def record_result(self, endpoint: str, method: str, latency: float, status: int, error: Optional[str]):
        key = f"{method} {endpoint}"
        if key not in self.results:
            self.results[key] = BenchmarkResult(endpoint=endpoint, method=method)
        
        r = self.results[key]
        r.total_requests += 1
        r.latencies.append(latency)
        r.status_codes[status] = r.status_codes.get(status, 0) + 1
        
        if 200 <= status < 400:
            r.successful += 1
        else:
            r.failed += 1
            if error:
                r.errors[error] = r.errors.get(error, 0) + 1
            elif status >= 400:
                r.errors[f"HTTP {status}"] = r.errors.get(f"HTTP {status}", 0) + 1
    
    # ==================== WORKLOADS ====================
    
    async def workload_health(self, client: httpx.AsyncClient):
        """GET /health"""
        latency, status, error = await self.make_request(client, "GET", "/health")
        self.record_result("/health", "GET", latency, status, error)
    
    async def workload_auth_me(self, client: httpx.AsyncClient):
        """GET /api/v1/auth/me"""
        latency, status, error = await self.make_request(client, "GET", "/api/v1/auth/me")
        self.record_result("/api/v1/auth/me", "GET", latency, status, error)
    
    async def workload_list_empleados(self, client: httpx.AsyncClient):
        """GET /api/v1/empleados?page=1&page_size=20"""
        page = random.randint(1, 5)
        latency, status, error = await self.make_request(
            client, "GET", f"/api/v1/empleados?page={page}&page_size=20"
        )
        self.record_result("/api/v1/empleados", "GET", latency, status, error)
    
    async def workload_search_empleados(self, client: httpx.AsyncClient):
        """GET /api/v1/empleados?search=..."""
        searches = ["Perez", "Gonzalez", "12345", "Admin", "Juan"]
        search = random.choice(searches)
        latency, status, error = await self.make_request(
            client, "GET", f"/api/v1/empleados?search={search}&page_size=20"
        )
        self.record_result("/api/v1/empleados?search", "GET", latency, status, error)
    
    async def workload_list_recibos(self, client: httpx.AsyncClient):
        """GET /api/v1/recibos?page=1&page_size=20"""
        page = random.randint(1, 3)
        latency, status, error = await self.make_request(
            client, "GET", f"/api/v1/recibos?page={page}&page_size=20"
        )
        self.record_result("/api/v1/recibos", "GET", latency, status, error)
    
    async def workload_portal_recibos(self, client: httpx.AsyncClient):
        """GET /api/v1/portal/mis-recibos (empleado)"""
        latency, status, error = await self.make_request(
            client, "GET", "/api/v1/portal/mis-recibos?page=1&page_size=20",
            role="empleado"
        )
        self.record_result("/api/v1/portal/mis-recibos", "GET", latency, status, error)
    
    async def workload_portal_profile(self, client: httpx.AsyncClient):
        """GET /api/v1/portal/mi-perfil (empleado)"""
        latency, status, error = await self.make_request(
            client, "GET", "/api/v1/portal/mi-perfil",
            role="empleado"
        )
        self.record_result("/api/v1/portal/mi-perfil", "GET", latency, status, error)
    
    async def workload_admin_stats(self, client: httpx.AsyncClient):
        """GET /api/v1/admin/estadisticas"""
        latency, status, error = await self.make_request(
            client, "GET", "/api/v1/admin/estadisticas"
        )
        self.record_result("/api/v1/admin/estadisticas", "GET", latency, status, error)
    
    async def workload_list_periodos(self, client: httpx.AsyncClient):
        """GET /api/v1/periodos"""
        latency, status, error = await self.make_request(client, "GET", "/api/v1/periodos?page=1&page_size=20")
        self.record_result("/api/v1/periodos", "GET", latency, status, error)
    
    async def workload_list_cargas(self, client: httpx.AsyncClient):
        """GET /api/v1/cargas"""
        latency, status, error = await self.make_request(client, "GET", "/api/v1/cargas?page=1&page_size=20")
        self.record_result("/api/v1/cargas", "GET", latency, status, error)
    
    async def workload_list_auditoria(self, client: httpx.AsyncClient):
        """GET /api/v1/admin/auditoria"""
        latency, status, error = await self.make_request(client, "GET", "/api/v1/admin/auditoria?page=1&page_size=50")
        self.record_result("/api/v1/admin/auditoria", "GET", latency, status, error)
    
    # Pesados (ejecutar con menor frecuencia)
    async def workload_generar_recibos_masivo(self, client: httpx.AsyncClient):
        """POST /api/v1/recibos/generar-masivo (solo admin, período existente)"""
        # Obtener un período válido primero
        # Para benchmark, usamos ID 1 asumiendo que existe
        latency, status, error = await self.make_request(
            client, "POST", "/api/v1/recibos/generar-masivo",
            json={"periodo_id": 1, "forzar_regeneracion": False}
        )
        self.record_result("/api/v1/recibos/generar-masivo", "POST", latency, status, error)
    
    def get_workloads(self, role: str = "admin") -> list[tuple]:
        """Retorna lista de (workload_func, weight) para el rol."""
        common = [
            (self.workload_health, 10),
            (self.workload_auth_me, 5),
            (self.workload_list_empleados, 20),
            (self.workload_search_empleados, 10),
            (self.workload_list_recibos, 15),
            (self.workload_list_periodos, 10),
            (self.workload_list_cargas, 5),
            (self.workload_list_auditoria, 5),
        ]
        
        if role == "empleado":
            return [
                (self.workload_health, 10),
                (self.workload_auth_me, 5),
                (self.workload_portal_recibos, 30),
                (self.workload_portal_profile, 10),
            ]
        
        admin_only = [
            (self.workload_admin_stats, 5),
            # (self.workload_generar_recibos_masivo, 1),  # Muy pesado, descomentar con cuidado
        ]
        
        return common + admin_only
    
    async def run_user_session(self, user_id: int, role: str, duration: float, progress: Progress, task_id):
        """Simula una sesión de usuario durante `duration` segundos."""
        async with httpx.AsyncClient(
            limits=httpx.Limits(max_connections=10, max_keepalive_connections=5),
            timeout=30
        ) as client:
            end_time = time.time() + duration
            workloads = self.get_workloads(role)
            
            # Flatten weighted workloads
            weighted = []
            for func, weight in workloads:
                weighted.extend([func] * weight)
            
            while time.time() < end_time and not self._stop:
                workload = random.choice(weighted)
                await workload(client)
                
                progress.advance(task_id)
                
                # Think time: 100-500ms
                await asyncio.sleep(random.uniform(0.1, 0.5))
    
    async def run_load_test(self):
        """Ejecuta el load test completo con fases."""
        console.print(Panel.fit(
            f"[bold]Load Test Configuration[/bold]\n"
            f"Base URL: {self.config.base_url}\n"
            f"Max Users: {self.config.max_users}\n"
            f"Ramp-up: {self.config.ramp_up_seconds}s\n"
            f"Sustained: {self.config.sustained_seconds}s\n"
            f"Spike: {self.config.spike_users} users for {self.config.spike_seconds}s",
            title="Benchmark Starting"
        ))
        
        # Setup tokens
        await self.setup_tokens()
        
        if not self.tokens:
            console.print("[red]No tokens obtained, aborting[/red]")
            return
        
        total_phases = 3  # warmup, ramp-up, sustained, spike
        phase_results = {}
        
        # ==================== PHASE 1: WARMUP ====================
        console.print("\n[bold cyan]Phase 1: Warmup (10 users, 10s)[/bold cyan]")
        warmup_users = min(10, self.config.max_users)
        await self._run_phase("warmup", warmup_users, self.config.warmup_seconds)
        
        # ==================== PHASE 2: RAMP-UP ====================
        console.print("\n[bold cyan]Phase 2: Ramp-up (10 → 100 users, 60s)[/bold cyan]")
        await self._run_ramp_up()
        
        # ==================== PHASE 3: SUSTAINED ====================
        console.print(f"\n[bold cyan]Phase 3: Sustained (100 users, {self.config.sustained_seconds}s)[/bold cyan]")
        await self._run_phase("sustained", self.config.max_users, self.config.sustained_seconds)
        
        # ==================== PHASE 4: SPIKE ====================
        console.print(f"\n[bold cyan]Phase 4: Spike (200 users, {self.config.spike_seconds}s)[/bold cyan]")
        await self._run_phase("spike", self.config.spike_users, self.config.spike_seconds)
        
        # ==================== RESULTS ====================
        self.print_results()
        self.save_results()
    
    async def _run_phase(self, name: str, num_users: int, duration: float):
        """Ejecuta una fase con N usuarios concurrentes."""
        self.active_users = num_users
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            TextColumn("• {task.completed} req"),
            console=console,
        ) as progress:
            task = progress.add_task(f"[green]{name}[/green]", total=num_users * int(duration * 2))
            
            # Split users: 70% admin, 30% empleado
            n_admin = int(num_users * 0.7)
            n_empleado = num_users - n_admin
            
            tasks = []
            for i in range(n_admin):
                tasks.append(self.run_user_session(i, "admin", duration, progress, task))
            for i in range(n_empleado):
                tasks.append(self.run_user_session(i + n_admin, "empleado", duration, progress, task))
            
            await asyncio.gather(*tasks)
        
        self.active_users = 0
    
    async def _run_ramp_up(self):
        """Ramp-up gradual de usuarios."""
        steps = 10
        step_duration = self.config.ramp_up_seconds / steps
        
        for step in range(1, steps + 1):
            current_users = int((self.config.max_users / steps) * step)
            self.active_users = current_users
            
            n_admin = int(current_users * 0.7)
            n_empleado = current_users - n_admin
            
            with Progress(
                SpinnerColumn(),
                TextColumn(f"[progress.description]Ramp-up step {step}/{steps} ({current_users} users)"),
                BarColumn(),
                TaskProgressColumn(),
                console=console,
            ) as progress:
                task = progress.add_task("ramp", total=current_users * int(step_duration * 2))
                
                tasks = []
                for i in range(n_admin):
                    tasks.append(self.run_user_session(i, "admin", step_duration, progress, task))
                for i in range(n_empleado):
                    tasks.append(self.run_user_session(i + n_admin, "empleado", step_duration, progress, task))
                
                await asyncio.gather(*tasks)
        
        self.active_users = 0
    
    def print_results(self):
        """Imprime tabla de resultados."""
        console.print("\n[bold]═══ BENCHMARK RESULTS ═══[/bold]\n")
        
        # Summary table
        table = Table(title="Endpoint Performance Summary")
        table.add_column("Endpoint", style="cyan")
        table.add_column("Method", style="magenta")
        table.add_column("Reqs", justify="right")
        table.add_column("OK", justify="right", style="green")
        table.add_column("Fail", justify="right", style="red")
        table.add_column("Err%", justify="right", style="red")
        table.add_column("P50 (ms)", justify="right")
        table.add_column("P95 (ms)", justify="right")
        table.add_column("P99 (ms)", justify="right")
        table.add_column("RPS", justify="right")
        
        all_pass = True
        for key, r in sorted(self.results.items()):
            s = r.summary()
            err_color = "red" if s["error_rate_pct"] > 5 else "yellow" if s["error_rate_pct"] > 1 else "green"
            p95_color = "red" if s["latency_ms"]["p95"] > 200 else "yellow" if s["latency_ms"]["p95"] > 100 else "green"
            
            if s["error_rate_pct"] > 5 or s["latency_ms"]["p95"] > 200:
                all_pass = False
            
            table.add_row(
                s["endpoint"],
                s["method"],
                str(s["total_requests"]),
                str(s["successful"]),
                str(s["failed"]),
                f"[{err_color}]{s['error_rate_pct']:.1f}%[/{err_color}]",
                f"{s['latency_ms']['p50']:.1f}",
                f"[{p95_color}]{s['latency_ms']['p95']:.1f}[/{p95_color}]",
                f"{s['latency_ms']['p99']:.1f}",
                f"{s['throughput_rps']:.1f}",
            )
        
        console.print(table)
        
        # Overall verdict
        total_reqs = sum(r.total_requests for r in self.results.values())
        total_fails = sum(r.failed for r in self.results.values())
        overall_err = (total_fails / total_reqs * 100) if total_reqs > 0 else 0
        
        verdict_panel = Panel.fit(
            f"[bold]Total Requests:[/bold] {total_reqs}\n"
            f"[bold]Total Errors:[/bold] {total_fails}\n"
            f"[bold]Error Rate:[/bold] {overall_err:.2f}%\n"
            f"[bold]Verdict:[/bold] {'✅ PASS' if all_pass and overall_err < 1 else '❌ FAIL'}",
            title="Overall Result",
            border_style="green" if all_pass and overall_err < 1 else "red"
        )
        console.print(verdict_panel)
    
    def save_results(self):
        """Guarda resultados en JSON."""
        output = {
            "timestamp": datetime.utcnow().isoformat(),
            "config": {
                "base_url": self.config.base_url,
                "max_users": self.config.max_users,
                "ramp_up_seconds": self.config.ramp_up_seconds,
                "sustained_seconds": self.config.sustained_seconds,
                "spike_users": self.config.spike_users,
                "spike_seconds": self.config.spike_seconds,
            },
            "results": {k: v.summary() for k, v in self.results.items()},
            "summary": {
                "total_requests": sum(r.total_requests for r in self.results.values()),
                "total_errors": sum(r.failed for r in self.results.values()),
                "overall_error_rate": sum(r.failed for r in self.results.values()) / max(1, sum(r.total_requests for r in self.results.values())),
            }
        }
        
        filename = f"benchmark_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
        with open(filename, "w") as f:
            json.dump(output, f, indent=2)
        
        console.print(f"\n[green]Results saved to {filename}[/green]")


# ==================== MICRO-BENCHMARKS ====================

async def run_microbenchmarks(base_url: str):
    """Ejecuta benchmarks específicos de endpoints críticos."""
    console.print("\n[bold]═══ MICRO-BENCHMARKS ═══[/bold]\n")
    
    async with httpx.AsyncClient(timeout=30) as client:
        # Login
        admin_token = None
        resp = await client.post(
            f"{base_url}/api/v1/auth/login",
            data={"username": "admin@clebc.gob.ve", "password": "Admin123!"}
        )
        if resp.status_code == 200:
            admin_token = resp.json().get("access_token")
        
        headers = {"Authorization": f"Bearer {admin_token}"} if admin_token else {}
        
        # Benchmark endpoints
        endpoints = [
            ("GET /health", "GET", "/health", None),
            ("GET /auth/me", "GET", "/api/v1/auth/me", headers),
            ("GET /empleados (page=1)", "GET", "/api/v1/empleados?page=1&page_size=20", headers),
            ("GET /empleados (search)", "GET", "/api/v1/empleados?search=Perez&page_size=20", headers),
            ("GET /recibos (page=1)", "GET", "/api/v1/recibos?page=1&page_size=20", headers),
            ("GET /periodos", "GET", "/api/v1/periodos?page=1&page_size=20", headers),
            ("GET /admin/estadisticas", "GET", "/api/v1/admin/estadisticas", headers),
            ("GET /portal/mis-recibos", "GET", "/api/v1/portal/mis-recibos?page=1&page_size=20", 
             {"Authorization": f"Bearer {admin_token}"} if admin_token else None),  # Use admin for test
        ]
        
        results = []
        
        for name, method, url, hdrs in endpoints:
            latencies = []
            errors = 0
            
            # Warmup
            for _ in range(3):
                await client.request(method, f"{base_url}{url}", headers=hdrs)
            
            # Benchmark
            for _ in range(50):
                start = time.perf_counter()
                try:
                    resp = await client.request(method, f"{base_url}{url}", headers=hdrs, timeout=10)
                    latency = time.perf_counter() - start
                    if 200 <= resp.status_code < 400:
                        latencies.append(latency)
                    else:
                        errors += 1
                except Exception:
                    errors += 1
            
            if latencies:
                latencies.sort()
                p50 = latencies[len(latencies)//2] * 1000
                p95 = latencies[int(len(latencies)*0.95)] * 1000
                p99 = latencies[int(len(latencies)*0.99)] * 1000
                avg = statistics.mean(latencies) * 1000
            else:
                p50 = p95 = p99 = avg = 0
            
            status = "✅" if p95 < 200 and errors == 0 else "⚠️" if p95 < 500 else "❌"
            results.append((name, p50, p95, p99, avg, errors, status))
        
        # Print table
        table = Table(title="Micro-benchmark Results (50 iterations each)")
        table.add_column("Endpoint", style="cyan")
        table.add_column("P50 (ms)", justify="right")
        table.add_column("P95 (ms)", justify="right")
        table.add_column("P99 (ms)", justify="right")
        table.add_column("Avg (ms)", justify="right")
        table.add_column("Errors", justify="right", style="red")
        table.add_column("Status", justify="center")
        
        for name, p50, p95, p99, avg, errors, status in results:
            p95_style = "green" if p95 < 200 else "yellow" if p95 < 500 else "red"
            table.add_row(
                name,
                f"{p50:.1f}",
                f"[{p95_style}]{p95:.1f}[/{p95_style}]",
                f"{p99:.1f}",
                f"{avg:.1f}",
                str(errors),
                status
            )
        
        console.print(table)


# ==================== DATABASE BENCHMARK ====================

async def run_db_benchmark(base_url: str):
    """Benchmark de operaciones de base de datos via API."""
    console.print("\n[bold]═══ DATABASE OPERATIONS BENCHMARK ═══[/bold]\n")
    
    # Requiere token admin
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            f"{base_url}/api/v1/auth/login",
            data={"username": "admin@clebc.gob.ve", "password": "Admin123!"}
        )
        if resp.status_code != 200:
            console.print("[red]Login failed[/red]")
            return
        token = resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Test 1: Crear 100 empleados
        console.print("[cyan]Test 1: Bulk create 100 empleados...[/cyan]")
        start = time.perf_counter()
        created = 0
        for i in range(100):
            emp_data = {
                "cedula": f"900000{i:02d}",
                "nombres": f"Test{i}",
                "apellidos": f"User{i}",
                "tipo_nomina": "ADMINISTRATIVOS",
                "fecha_ingreso": "2020-01-01",
                "sueldo_base": 5000.00,
            }
            resp = await client.post(f"{base_url}/api/v1/empleados", json=emp_data, headers=headers)
            if resp.status_code == 201:
                created += 1
        elapsed = time.perf_counter() - start
        console.print(f"  Created: {created}/100 in {elapsed:.2f}s ({created/elapsed:.1f} ops/s)")
        
        # Test 2: Listar con paginación (offset 5000)
        console.print("[cyan]Test 2: Pagination at offset 5000...[/cyan]")
        start = time.perf_counter()
        resp = await client.get(f"{base_url}/api/v1/empleados?page=250&page_size=20", headers=headers)
        elapsed = time.perf_counter() - start
        console.print(f"  Page 250: {elapsed*1000:.1f}ms (status: {resp.status_code})")
        
        # Test 3: Generar recibos masivo (100 empleados)
        console.print("[cyan]Test 3: Generar 100 recibos masivo...[/cyan]")
        # Necesita período existente - asumimos ID 1
        start = time.perf_counter()
        resp = await client.post(
            f"{base_url}/api/v1/recibos/generar-masivo",
            json={"periodo_id": 1, "forzar_regeneracion": False},
            headers=headers,
            timeout=120
        )
        elapsed = time.perf_counter() - start
        if resp.status_code == 200:
            data = resp.json()
            console.print(f"  Generated: {len(data)} recibos in {elapsed:.2f}s ({len(data)/elapsed:.1f} recibos/s)")
        else:
            console.print(f"  Failed: {resp.status_code} - {resp.text[:200]}")
        
        # Test 4: PDF generation individual
        console.print("[cyan]Test 4: PDF generation (1 recibo)...[/cyan]")
        # Obtener un recibo ID
        resp = await client.get(f"{base_url}/api/v1/recibos?page=1&page_size=1", headers=headers)
        if resp.status_code == 200 and resp.json():
            recibo_id = resp.json()[0]["id"]
            start = time.perf_counter()
            resp = await client.post(f"{base_url}/api/v1/recibos/{recibo_id}/pdf", headers=headers, timeout=60)
            elapsed = time.perf_counter() - start
            console.print(f"  PDF: {elapsed*1000:.1f}ms (status: {resp.status_code})")


# ==================== MAIN ====================

def parse_args():
    parser = argparse.ArgumentParser(description="Recibos CLEBC Benchmark Suite")
    parser.add_argument("--url", default="http://localhost:8000", help="Base URL of API")
    parser.add_argument("--users", type=int, default=100, help="Max concurrent users")
    parser.add_argument("--duration", type=int, default=300, help="Sustained duration (seconds)")
    parser.add_argument("--ramp", type=int, default=60, help="Ramp-up duration (seconds)")
    parser.add_argument("--spike-users", type=int, default=200, help="Spike test users")
    parser.add_argument("--spike-duration", type=int, default=30, help="Spike duration (seconds)")
    parser.add_argument("--micro", action="store_true", help="Run micro-benchmarks only")
    parser.add_argument("--db", action="store_true", help="Run database benchmarks only")
    parser.add_argument("--full", action="store_true", help="Run full load test")
    return parser.parse_args()


async def main():
    args = parse_args()
    
    config = LoadTestConfig(
        base_url=args.url,
        max_users=args.users,
        ramp_up_seconds=args.ramp,
        sustained_seconds=args.duration,
        spike_users=args.spike_users,
        spike_seconds=args.spike_duration,
    )
    
    tester = LoadTester(config)
    
    if args.micro:
        await run_microbenchmarks(args.url)
    elif args.db:
        await run_db_benchmark(args.url)
    elif args.full:
        await tester.run_load_test()
    else:
        # Default: micro + quick load test
        await run_microbenchmarks(args.url)
        
        # Quick load test: 20 users for 30s
        config.max_users = 20
        config.ramp_up_seconds = 10
        config.sustained_seconds = 30
        config.spike_users = 0
        
        tester = LoadTester(config)
        await tester.run_load_test()


if __name__ == "__main__":
    asyncio.run(main())