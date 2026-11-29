"""
Tests E2E para operaciones CRUD completas:
- Empleados: create → read → update → delete (soft)
- Períodos: create → update estado → delete
- Cargas: upload CSV → procesar → verificar resultados
- Recibos: generar masivo → listar → descargar PDF
- Portal: mis recibos → descargar → ver HTML
- Admin: usuarios → auditoría → stats → backup
"""
import io
import json
import pytest
from datetime import date, datetime
from decimal import Decimal
from httpx import AsyncClient
from app.services.auditoria import registrar_auditoria

pytestmark = [pytest.mark.e2e, pytest.mark.asyncio]


class TestEmpleadosCRUD:
    """Tests CRUD completos para Empleados."""

    async def test_create_empleado(self, client: AsyncClient, auth_headers_admin, test_periodo):
        """Test crear empleado."""
        emp_data = {
            "cedula": "20000001",
            "nombres": "Carlos",
            "apellidos": "Rodríguez",
            "tipo_nomina": "ADMINISTRATIVOS",
            "fecha_ingreso": "2022-03-15",
            "cargo": "Analista",
            "departamento": "TECNOLOGÍA",
            "institucion": "CLEBC",
            "sueldo_base": 4500.00,
            "prima_profesionalizacion": 450.00,
            "prima_antiguedad": 150.00,
            "prima_hijo": 100.00,
            "activo": True,
        }

        response = await client.post("/api/v1/empleados", headers=auth_headers_admin, json=emp_data)

        assert response.status_code == 201
        data = response.json()
        assert data["cedula"] == emp_data["cedula"]
        assert data["nombres"] == emp_data["nombres"]
        assert data["apellidos"] == emp_data["apellidos"]
        assert data["nombre_completo"] == "Rodríguez Carlos"
        assert data["activo"] is True
        assert "id" in data

    async def test_create_empleado_duplicate_cedula_fails(self, client: AsyncClient, auth_headers_admin, test_empleado):
        """Test crear empleado con cédula duplicada falla."""
        emp_data = {
            "cedula": test_empleado.cedula,
            "nombres": "Otro",
            "apellidos": "Empleado",
            "tipo_nomina": "OBREROS FIJOS",
            "fecha_ingreso": "2023-01-01",
        }

        response = await client.post("/api/v1/empleados", headers=auth_headers_admin, json=emp_data)

        assert response.status_code == 400
        assert "cédula ya está registrada" in response.json()["detail"]

    async def test_list_empleados_paginated(self, client: AsyncClient, auth_headers_admin, test_empleados_batch):
        """Test listar empleados con paginación."""
        response = await client.get("/api/v1/empleados?page=1&page_size=5", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 5
        assert all("id" in emp for emp in data)

    async def test_list_empleados_with_search(self, client: AsyncClient, auth_headers_admin, test_empleados_batch):
        """Test listar empleados con búsqueda."""
        # Buscar por nombre del primer empleado
        search_term = test_empleados_batch[0].nombres
        response = await client.get(f"/api/v1/empleados?search={search_term}", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1
        assert any(search_term in emp["nombres"] for emp in data)

    async def test_list_empleados_filter_tipo_nomina(self, client: AsyncClient, auth_headers_admin, test_empleados_batch):
        """Test filtrar empleados por tipo de nómina."""
        response = await client.get("/api/v1/empleados?tipo_nomina=ADMINISTRATIVOS", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert all(emp["tipo_nomina"] == "ADMINISTRATIVOS" for emp in data)

    async def test_list_empleados_filter_activo(self, client: AsyncClient, auth_headers_admin, test_empleados_batch, db_session):
        """Test filtrar empleados por estado activo."""
        # Desactivar primer empleado
        test_empleados_batch[0].activo = False
        await db_session.commit()

        response = await client.get("/api/v1/empleados?activo=true", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert all(emp["activo"] is True for emp in data)

    async def test_get_empleado_by_id(self, client: AsyncClient, auth_headers_admin, test_empleado):
        """Test obtener empleado por ID."""
        response = await client.get(f"/api/v1/empleados/{test_empleado.id}", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_empleado.id
        assert data["cedula"] == test_empleado.cedula

    async def test_get_empleado_not_found(self, client: AsyncClient, auth_headers_admin):
        """Test obtener empleado inexistente."""
        response = await client.get("/api/v1/empleados/99999", headers=auth_headers_admin)

        assert response.status_code == 404

    async def test_update_empleado(self, client: AsyncClient, auth_headers_admin, test_empleado):
        """Test actualizar empleado."""
        update_data = {
            "nombres": "Carlos Alberto",
            "cargo": "Analista Senior",
            "sueldo_base": 5000.00,
        }

        response = await client.put(
            f"/api/v1/empleados/{test_empleado.id}",
            headers=auth_headers_admin,
            json=update_data,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["nombres"] == "Carlos Alberto"
        assert data["cargo"] == "Analista Senior"
        assert float(data["sueldo_base"]) == 5000.00

    async def test_update_empleado_cedula_unique(self, client: AsyncClient, auth_headers_admin, test_empleado, test_empleados_batch, db_session):
        """Test actualizar cédula a una que ya existe falla."""
        other_cedula = test_empleados_batch[0].cedula

        response = await client.put(
            f"/api/v1/empleados/{test_empleado.id}",
            headers=auth_headers_admin,
            json={"cedula": other_cedula},
        )

        assert response.status_code == 400
        assert "cédula ya está registrada" in response.json()["detail"]

    async def test_delete_empleado_soft_delete(self, client: AsyncClient, auth_headers_admin, test_empleado):
        """Test eliminar empleado (soft delete)."""
        response = await client.delete(f"/api/v1/empleados/{test_empleado.id}", headers=auth_headers_admin)

        assert response.status_code == 204

        # Verificar que está inactivo
        get_response = await client.get(f"/api/v1/empleados/{test_empleado.id}", headers=auth_headers_admin)
        assert get_response.status_code == 200
        assert get_response.json()["activo"] is False

    async def test_delete_empleado_rrhh_forbidden(self, client: AsyncClient, auth_headers_rrhh, test_empleado):
        """Test que RRHH no puede eliminar empleados (solo admin)."""
        response = await client.delete(f"/api/v1/empleados/{test_empleado.id}", headers=auth_headers_rrhh)
        assert response.status_code == 403

    async def test_get_tipos_nomina(self, client: AsyncClient, auth_headers_admin, test_empleados_batch):
        """Test obtener tipos de nómina únicos."""
        response = await client.get("/api/v1/empleados/tipos-nomina", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert "ADMINISTRATIVOS" in data
        assert "OBREROS FIJOS" in data

    async def test_empleado_recibos_history(self, client: AsyncClient, auth_headers_admin, test_empleado, test_periodo, test_conceptos, db_session):
        """Test obtener historial de recibos de empleado."""
        # Crear recibo primero
        recibo = Recibo(
            empleado_id=test_empleado.id,
            periodo_id=test_periodo.id,
            fecha_emision=date.today(),
            total_asignaciones=Decimal("5000.00"),
            total_deducciones=Decimal("500.00"),
            neto_a_cobrar=Decimal("4500.00"),
            ajuste_centavos=Decimal("0"),
            estado=EstadoRecibo.GENERADO,
            generado_por=1,
        )
        db_session.add(recibo)
        await db_session.commit()
        await db_session.refresh(recibo)

        # Agregar detalle
        detalle = ReciboDetalle(recibo_id=recibo.id, concepto_id=test_conceptos[0].id, valor=Decimal("5000.00"), orden=1)
        db_session.add(detalle)
        await db_session.commit()

        response = await client.get(f"/api/v1/empleados/{test_empleado.id}/recibos", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 1
        assert data[0]["id"] == recibo.id


class TestPeriodosCRUD:
    """Tests CRUD completos para Períodos."""

    async def test_create_periodo(self, client: AsyncClient, auth_headers_admin):
        """Test crear período."""
        periodo_data = {
            "anio": 2024,
            "mes": 2,
            "quincena": 1,
            "fecha_inicio": "2024-02-01",
            "fecha_fin": "2024-02-15",
            "fecha_pago": "2024-02-16",
            "estado": "ABIERTO",
        }

        response = await client.post("/api/v1/periodos", headers=auth_headers_admin, json=periodo_data)

        assert response.status_code == 201
        data = response.json()
        assert data["anio"] == 2024
        assert data["mes"] == 2
        assert data["quincena"] == 1
        assert data["estado"] == "abierto"
        assert "id" in data

    async def test_create_periodo_duplicate_fails(self, client: AsyncClient, auth_headers_admin, test_periodo):
        """Test crear período duplicado falla."""
        periodo_data = {
            "anio": test_periodo.anio,
            "mes": test_periodo.mes,
            "quincena": test_periodo.quincena,
            "fecha_inicio": "2024-01-01",
            "fecha_fin": "2024-01-15",
            "fecha_pago": "2024-01-16",
        }

        response = await client.post("/api/v1/periodos", headers=auth_headers_admin, json=periodo_data)

        assert response.status_code == 400
        assert "ya existe un período" in response.json()["detail"]

    async def test_list_periodos(self, client: AsyncClient, auth_headers_admin, test_periodos_batch):
        """Test listar períodos."""
        response = await client.get("/api/v1/periodos", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 24  # 12 meses * 2 quincenas

    async def test_list_periodos_filter_estado(self, client: AsyncClient, auth_headers_admin, test_periodos_batch):
        """Test filtrar períodos por estado."""
        response = await client.get("/api/v1/periodos?estado=cerrado", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert all(p["estado"] == "cerrado" for p in data)

    async def test_list_periodos_filter_anio(self, client: AsyncClient, auth_headers_admin, test_periodos_batch):
        """Test filtrar períodos por año."""
        response = await client.get("/api/v1/periodos?anio=2024", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert all(p["anio"] == 2024 for p in data)

    async def test_get_periodo_by_id(self, client: AsyncClient, auth_headers_admin, test_periodo):
        """Test obtener período por ID."""
        response = await client.get(f"/api/v1/periodos/{test_periodo.id}", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == test_periodo.id

    async def test_update_periodo(self, client: AsyncClient, auth_headers_admin, test_periodo):
        """Test actualizar período."""
        update_data = {"estado": "cerrado", "fecha_pago": "2024-01-20"}

        response = await client.put(
            f"/api/v1/periodos/{test_periodo.id}",
            headers=auth_headers_admin,
            json=update_data,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["estado"] == "cerrado"
        assert data["fecha_pago"] == "2024-01-20"

    async def test_update_periodo_duplicate_fails(self, client: AsyncClient, auth_headers_admin, test_periodo, test_periodos_batch):
        """Test actualizar período a uno que ya existe falla."""
        other = test_periodos_batch[1]
        update_data = {"anio": other.anio, "mes": other.mes, "quincena": other.quincena}

        response = await client.put(
            f"/api/v1/periodos/{test_periodo.id}",
            headers=auth_headers_admin,
            json=update_data,
        )

        assert response.status_code == 400
        assert "ya existe un período" in response.json()["detail"]

    async def test_delete_periodo_no_recibos(self, client: AsyncClient, auth_headers_admin, test_periodo):
        """Test eliminar período sin recibos."""
        response = await client.delete(f"/api/v1/periodos/{test_periodo.id}", headers=auth_headers_admin)

        assert response.status_code == 204

        # Verificar que no existe
        get_response = await client.get(f"/api/v1/periodos/{test_periodo.id}", headers=auth_headers_admin)
        assert get_response.status_code == 404

    async def test_delete_periodo_with_recibos_fails(self, client: AsyncClient, auth_headers_admin, test_periodo, test_empleado, test_conceptos, db_session):
        """Test eliminar período con recibos falla."""
        # Crear recibo
        recibo = Recibo(
            empleado_id=test_empleado.id,
            periodo_id=test_periodo.id,
            fecha_emision=date.today(),
            total_asignaciones=Decimal("1000"),
            total_deducciones=Decimal("100"),
            neto_a_cobrar=Decimal("900"),
            ajuste_centavos=Decimal("0"),
            estado=EstadoRecibo.GENERADO,
            generado_por=1,
        )
        db_session.add(recibo)
        await db_session.commit()

        response = await client.delete(f"/api/v1/periodos/{test_periodo.id}", headers=auth_headers_admin)

        assert response.status_code == 400
        assert "recibos generados" in response.json()["detail"]


class TestCargasMasivas:
    """Tests para Cargas Masivas."""

    async def test_upload_csv(self, client: AsyncClient, auth_headers_admin):
        """Test subir archivo CSV."""
        csv_content = b"cedula,nombres,apellidos,sueldo_base\n12345678,Juan,Perez,5000\n"
        files = {"archivo": ("test.csv", io.BytesIO(csv_content), "text/csv")}

        response = await client.post(
            "/api/v1/cargas/upload",
            headers=auth_headers_admin,
            files=files,
            data={"tipo_archivo": "CSV"},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["archivo_original"] == "test.csv"
        assert data["tipo_archivo"] == "CSV"
        assert data["estado"] == "pendiente"
        assert "id" in data

    async def test_upload_xlsx(self, client: AsyncClient, auth_headers_admin):
        """Test subir archivo XLSX."""
        # Crear archivo XLSX simple
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["cedula", "nombres", "apellidos", "sueldo_base"])
        ws.append(["87654321", "Maria", "Gonzalez", 4500])
        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)

        files = {"archivo": ("test.xlsx", buffer, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}

        response = await client.post(
            "/api/v1/cargas/upload",
            headers=auth_headers_admin,
            files=files,
            data={"tipo_archivo": "XLSX"},
        )

        assert response.status_code == 201
        data = response.json()
        assert data["tipo_archivo"] == "XLSX"

    async def test_upload_invalid_type_fails(self, client: AsyncClient, auth_headers_admin):
        """Test subir tipo de archivo inválido falla."""
        files = {"archivo": ("test.txt", io.BytesIO(b"content"), "text/plain")}

        response = await client.post(
            "/api/v1/cargas/upload",
            headers=auth_headers_admin,
            files=files,
            data={"tipo_archivo": "TXT"},
        )

        assert response.status_code == 400
        assert "no soportado" in response.json()["detail"]

    async def test_list_cargas(self, client: AsyncClient, auth_headers_admin, db_session, admin_user):
        """Test listar cargas masivas."""
        # Crear algunas cargas
        for i in range(3):
            carga = CargaMasiva(
                archivo_original=f"carga_{i}.csv",
                tipo_archivo="CSV",
                estado=EstadoCarga.COMPLETADO if i % 2 == 0 else EstadoCarga.PENDIENTE,
                subido_por=admin_user.id,
                registros_procesados=100,
                registros_exitosos=95,
                registros_con_error=5,
            )
            db_session.add(carga)
        await db_session.commit()

        response = await client.get("/api/v1/cargas", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 3

    async def test_get_carga_detalle(self, client: AsyncClient, auth_headers_admin, db_session, admin_user):
        """Test obtener detalle de carga con errores."""
        errores = [{"fila": 5, "campo": "cedula", "error": "Formato inválido"}, {"fila": 10, "campo": "sueldo", "error": "Valor negativo"}]
        carga = CargaMasiva(
            archivo_original="test_errores.csv",
            tipo_archivo="CSV",
            estado=EstadoCarga.COMPLETADO,
            subido_por=admin_user.id,
            registros_procesados=100,
            registros_exitosos=98,
            registros_con_error=2,
            detalles_errores=json.dumps(errores),
        )
        db_session.add(carga)
        await db_session.commit()
        await db_session.refresh(carga)

        response = await client.get(f"/api/v1/cargas/{carga.id}", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert data["registros_con_error"] == 2
        assert len(data["detalles_errores"]) == 2
        assert data["detalles_errores"][0]["fila"] == 5

    async def test_procesar_carga_pendiente(self, client: AsyncClient, auth_headers_admin, db_session, admin_user):
        """Test procesar carga pendiente."""
        carga = CargaMasiva(
            archivo_original="pendiente.csv",
            tipo_archivo="CSV",
            estado=EstadoCarga.PENDIENTE,
            subido_por=admin_user.id,
        )
        db_session.add(carga)
        await db_session.commit()
        await db_session.refresh(carga)

        response = await client.post(f"/api/v1/cargas/{carga.id}/procesar", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert data["estado"] == "completado"
        assert data["finalizado_en"] is not None

    async def test_procesar_carga_no_pendiente_fails(self, client: AsyncClient, auth_headers_admin, db_session, admin_user):
        """Test procesar carga que no está pendiente falla."""
        carga = CargaMasiva(
            archivo_original="ya_procesada.csv",
            tipo_archivo="CSV",
            estado=EstadoCarga.COMPLETADO,
            subido_por=admin_user.id,
        )
        db_session.add(carga)
        await db_session.commit()
        await db_session.refresh(carga)

        response = await client.post(f"/api/v1/cargas/{carga.id}/procesar", headers=auth_headers_admin)

        assert response.status_code == 400
        assert "no está en estado pendiente" in response.json()["detail"]

    async def test_delete_carga(self, client: AsyncClient, auth_headers_admin, db_session, admin_user):
        """Test eliminar carga (solo admin)."""
        carga = CargaMasiva(
            archivo_original="a_eliminar.csv",
            tipo_archivo="CSV",
            estado=EstadoCarga.PENDIENTE,
            subido_por=admin_user.id,
        )
        db_session.add(carga)
        await db_session.commit()
        await db_session.refresh(carga)

        response = await client.delete(f"/api/v1/cargas/{carga.id}", headers=auth_headers_admin)

        assert response.status_code == 204


class TestRecibosCRUD:
    """Tests CRUD completos para Recibos."""

    async def test_generar_recibos_masivo(self, client: AsyncClient, auth_headers_admin, test_periodo, test_empleados_batch, test_conceptos):
        """Test generación masiva de recibos."""
        data = {"periodo_id": test_periodo.id, "forzar_regeneracion": False}

        response = await client.post("/api/v1/recibos/generar-masivo", headers=auth_headers_admin, json=data)

        assert response.status_code == 200
        recibos = response.json()
        assert isinstance(recibos, list)
        assert len(recibos) == 10  # 10 empleados
        assert all(r["estado"] == "generado" for r in recibos)
        assert all("detalles" in r for r in recibos)
        assert all(len(r["detalles"]) > 0 for r in recibos)

    async def test_generar_recibos_masivo_forzar(self, client: AsyncClient, auth_headers_admin, test_periodo, test_empleados_batch, test_conceptos, db_session):
        """Test forzar regeneración de recibos."""
        # Generar primera vez
        await client.post("/api/v1/recibos/generar-masivo", headers=auth_headers_admin, json={"periodo_id": test_periodo.id})

        # Forzar regeneración
        response = await client.post(
            "/api/v1/recibos/generar-masivo",
            headers=auth_headers_admin,
            json={"periodo_id": test_periodo.id, "forzar_regeneracion": True},
        )

        assert response.status_code == 200
        recibos = response.json()
        assert len(recibos) == 10

    async def test_generar_recibos_periodo_inexistente(self, client: AsyncClient, auth_headers_admin):
        """Test generar recibos para período inexistente."""
        response = await client.post(
            "/api/v1/recibos/generar-masivo",
            headers=auth_headers_admin,
            json={"periodo_id": 99999},
        )

        assert response.status_code == 404

    async def test_list_recibos(self, client: AsyncClient, auth_headers_admin, test_periodo, test_empleados_batch, test_conceptos, db_session):
        """Test listar recibos con filtros."""
        # Generar recibos primero
        await client.post("/api/v1/recibos/generar-masivo", headers=auth_headers_admin, json={"periodo_id": test_periodo.id})

        response = await client.get(f"/api/v1/recibos?periodo_id={test_periodo.id}", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 10

    async def test_list_recibos_filter_empleado(self, client: AsyncClient, auth_headers_admin, test_periodo, test_empleados_batch, test_conceptos, db_session):
        """Test filtrar recibos por empleado."""
        await client.post("/api/v1/recibos/generar-masivo", headers=auth_headers_admin, json={"periodo_id": test_periodo.id})

        emp_id = test_empleados_batch[0].id
        response = await client.get(f"/api/v1/recibos?empleado_id={emp_id}", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["empleado_id"] == emp_id

    async def test_get_recibo_detalle(self, client: AsyncClient, auth_headers_admin, test_periodo, test_empleados_batch, test_conceptos, db_session):
        """Test obtener detalle de recibo."""
        await client.post("/api/v1/recibos/generar-masivo", headers=auth_headers_admin, json={"periodo_id": test_periodo.id})

        list_response = await client.get(f"/api/v1/recibos?periodo_id={test_periodo.id}", headers=auth_headers_admin)
        recibo_id = list_response.json()[0]["id"]

        response = await client.get(f"/api/v1/recibos/{recibo_id}", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == recibo_id
        assert "detalles" in data
        assert len(data["detalles"]) > 0

    async def test_update_recibo_estado(self, client: AsyncClient, auth_headers_admin, test_periodo, test_empleados_batch, test_conceptos, db_session):
        """Test actualizar estado de recibo."""
        await client.post("/api/v1/recibos/generar-masivo", headers=auth_headers_admin, json={"periodo_id": test_periodo.id})

        list_response = await client.get(f"/api/v1/recibos?periodo_id={test_periodo.id}", headers=auth_headers_admin)
        recibo_id = list_response.json()[0]["id"]

        response = await client.put(
            f"/api/v1/recibos/{recibo_id}/estado",
            headers=auth_headers_admin,
            json="ENTREGADO",
        )

        assert response.status_code == 200
        data = response.json()
        assert data["estado"] == "entregado"

    async def test_delete_recibo_anular(self, client: AsyncClient, auth_headers_admin, test_periodo, test_empleados_batch, test_conceptos, db_session):
        """Test anular recibo (solo admin)."""
        await client.post("/api/v1/recibos/generar-masivo", headers=auth_headers_admin, json={"periodo_id": test_periodo.id})

        list_response = await client.get(f"/api/v1/recibos?periodo_id={test_periodo.id}", headers=auth_headers_admin)
        recibo_id = list_response.json()[0]["id"]

        response = await client.delete(f"/api/v1/recibos/{recibo_id}", headers=auth_headers_admin)

        assert response.status_code == 204

        # Verificar estado ANULADO
        get_response = await client.get(f"/api/v1/recibos/{recibo_id}", headers=auth_headers_admin)
        assert get_response.json()["estado"] == "anulado"


class TestPortalEmpleado:
    """Tests del Portal del Empleado."""

    async def test_mi_perfil(self, client: AsyncClient, auth_headers_empleado, empleado_user, test_empleado):
        """Test obtener mi perfil."""
        response = await client.get("/api/v1/portal/mi-perfil", headers=auth_headers_empleado)

        assert response.status_code == 200
        data = response.json()
        assert data["cedula"] == empleado_user.cedula
        assert data["nombre_completo"] == test_empleado.nombre_completo

    async def test_mis_recibos(self, client: AsyncClient, auth_headers_empleado, empleado_user, test_empleado, test_periodo, test_conceptos, db_session, auth_headers_admin):
        """Test listar mis recibos."""
        # Generar recibos como admin
        await client.post("/api/v1/recibos/generar-masivo", headers=auth_headers_admin, json={"periodo_id": test_periodo.id})

        # Consultar como empleado
        response = await client.get("/api/v1/portal/mis-recibos", headers=auth_headers_empleado)

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        assert all("periodo_nombre" in r for r in data)
        assert all("neto_a_cobrar" in r for r in data)

    async def test_mis_recibos_filter_anio_mes(self, client: AsyncClient, auth_headers_empleado, empleado_user, test_empleado, test_periodo, test_conceptos, db_session, auth_headers_admin):
        """Test filtrar mis recibos por año y mes."""
        await client.post("/api/v1/recibos/generar-masivo", headers=auth_headers_admin, json={"periodo_id": test_periodo.id})

        response = await client.get(f"/api/v1/portal/mis-recibos?anio=2024&mes=1", headers=auth_headers_empleado)

        assert response.status_code == 200
        data = response.json()
        assert all(r["periodo_nombre"].startswith("1ª Quincena Enero") for r in data)

    async def test_mi_recibo_detalle(self, client: AsyncClient, auth_headers_empleado, empleado_user, test_empleado, test_periodo, test_conceptos, db_session, auth_headers_admin):
        """Test obtener detalle de un recibo propio."""
        await client.post("/api/v1/recibos/generar-masivo", headers=auth_headers_admin, json={"periodo_id": test_periodo.id})

        list_response = await client.get("/api/v1/portal/mis-recibos", headers=auth_headers_empleado)
        recibo_id = list_response.json()[0]["id"]

        response = await client.get(f"/api/v1/portal/mis-recibos/{recibo_id}", headers=auth_headers_empleado)

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == recibo_id

    async def test_recibos_no_ajenos(self, client: AsyncClient, auth_headers_empleado, empleado_user, test_empleados_batch, test_periodo, test_conceptos, db_session, auth_headers_admin):
        """Test que empleado no ve recibos de otros."""
        # Generar recibos para todos
        await client.post("/api/v1/recibos/generar-masivo", headers=auth_headers_admin, json={"periodo_id": test_periodo.id})

        # Obtener ID de recibo de OTRO empleado
        other_emp = test_empleados_batch[0]
        from app.models.recibo import Recibo
        result = await db_session.execute(
            select(Recibo).where(Recibo.empleado_id == other_emp.id, Recibo.periodo_id == test_periodo.id)
        )
        other_recibo = result.scalar_one()

        # Intentar acceder
        response = await client.get(f"/api/v1/portal/mis-recibos/{other_recibo.id}", headers=auth_headers_empleado)

        assert response.status_code == 404

    async def test_anios_disponibles(self, client: AsyncClient, auth_headers_empleado, empleado_user, test_empleado, test_periodos_batch, test_conceptos, db_session, auth_headers_admin):
        """Test obtener años con recibos disponibles."""
        # Generar recibos para algunos períodos
        for p in test_periodos_batch[:4]:
            await client.post("/api/v1/recibos/generar-masivo", headers=auth_headers_admin, json={"periodo_id": p.id})

        response = await client.get("/api/v1/portal/recibos-disponibles/anios", headers=auth_headers_empleado)

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert 2024 in data


class TestAdminEndpoints:
    """Tests de endpoints de Administración."""

    async def test_list_usuarios(self, client: AsyncClient, auth_headers_admin, admin_user, rrhh_user, empleado_user):
        """Test listar usuarios."""
        response = await client.get("/api/v1/admin/usuarios", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 3
        assert all("id" in u and "email" in u and "rol" in u for u in data)

    async def test_list_usuarios_filter_rol(self, client: AsyncClient, auth_headers_admin, admin_user, rrhh_user, empleado_user):
        """Test filtrar usuarios por rol."""
        response = await client.get("/api/v1/admin/usuarios?rol=admin", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert all(u["rol"] == "admin" for u in data)

    async def test_list_usuarios_filter_activo(self, client: AsyncClient, auth_headers_admin, admin_user, empleado_user, db_session):
        """Test filtrar usuarios por estado activo."""
        empleado_user.activo = False
        await db_session.commit()

        response = await client.get("/api/v1/admin/usuarios?activo=true", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert all(u["activo"] is True for u in data)

    async def test_get_usuario(self, client: AsyncClient, auth_headers_admin, empleado_user):
        """Test obtener usuario por ID."""
        response = await client.get(f"/api/v1/admin/usuarios/{empleado_user.id}", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == empleado_user.id
        assert data["email"] == empleado_user.email

    async def test_update_usuario_rol(self, client: AsyncClient, auth_headers_admin, empleado_user):
        """Test actualizar rol de usuario."""
        response = await client.put(
            f"/api/v1/admin/usuarios/{empleado_user.id}",
            headers=auth_headers_admin,
            json={"rol": "rrhh"},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["rol"] == "rrhh"

    async def test_update_usuario_no_ultimo_admin(self, client: AsyncClient, auth_headers_admin, admin_user):
        """Test no permitir desactivar último admin."""
        response = await client.put(
            f"/api/v1/admin/usuarios/{admin_user.id}",
            headers=auth_headers_admin,
            json={"activo": False},
        )

        assert response.status_code == 400
        assert "último administrador" in response.json()["detail"]

    async def test_delete_usuario_soft(self, client: AsyncClient, auth_headers_admin, empleado_user):
        """Test desactivar usuario (soft delete)."""
        response = await client.delete(f"/api/v1/admin/usuarios/{empleado_user.id}", headers=auth_headers_admin)

        assert response.status_code == 204

        # Verificar inactivo
        get_response = await client.get(f"/api/v1/admin/usuarios/{empleado_user.id}", headers=auth_headers_admin)
        assert get_response.json()["activo"] is False

    async def test_delete_usuario_self_forbidden(self, client: AsyncClient, auth_headers_admin, admin_user):
        """Test no permitir auto-desactivación."""
        response = await client.delete(f"/api/v1/admin/usuarios/{admin_user.id}", headers=auth_headers_admin)

        assert response.status_code == 400
        assert "propio usuario" in response.json()["detail"]

    async def test_reset_2fa_usuario(self, client: AsyncClient, auth_headers_admin, empleado_with_2fa):
        """Test resetear 2FA de usuario (admin)."""
        response = await client.post(
            f"/api/v1/admin/usuarios/{empleado_with_2fa.id}/reset-2fa",
            headers=auth_headers_admin,
        )

        assert response.status_code == 200
        assert "reseteado" in response.json()["message"].lower()

    async def test_get_auditoria_logs(self, client: AsyncClient, auth_headers_admin, db_session, admin_user):
        """Test obtener logs de auditoría."""
        # Crear algunos logs
        for i in range(5):
            await registrar_auditoria(
                db=db_session,
                usuario_id=admin_user.id,
                accion=f"TEST_ACTION_{i}",
                entidad="test",
                entidad_id=i,
            )

        response = await client.get("/api/v1/admin/auditoria", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 5
        assert all("accion" in log and "entidad" in log for log in data)

    async def test_get_auditoria_filter(self, client: AsyncClient, auth_headers_admin, db_session, admin_user):
        """Test filtrar auditoría."""
        await registrar_auditoria(db=db_session, usuario_id=admin_user.id, accion="CREATE_EMPLEADO", entidad="empleados", entidad_id=1)
        await registrar_auditoria(db=db_session, usuario_id=admin_user.id, accion="CREATE_PERIODO", entidad="periodos", entidad_id=1)

        response = await client.get("/api/v1/admin/auditoria?entidad=empleados", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert all(log["entidad"] == "empleados" for log in data)

    async def test_get_estadisticas(self, client: AsyncClient, auth_headers_admin, admin_user, rrhh_user, empleado_user, test_empleados_batch):
        """Test obtener estadísticas del sistema."""
        response = await client.get("/api/v1/admin/estadisticas", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert "usuarios_por_rol" in data
        assert "empleados_activos" in data
        assert "auditoria_ultimas_24h" in data
        assert data["usuarios_por_rol"]["admin"] >= 1
        assert data["empleados_activos"] >= 10

    async def test_get_trabajadores_breakdown(self, client: AsyncClient, auth_headers_admin, db_session, test_empleados_batch):
        """Test obtener breakdown de trabajadores por tipo_empleado."""
        # Actualizar algunos empleados con diferentes tipos
        test_empleados_batch[0].tipo_empleado = "FIJO"
        test_empleados_batch[1].tipo_empleado = "FIJO"
        test_empleados_batch[2].tipo_empleado = "CONTRATADO"
        test_empleados_batch[3].tipo_empleado = "OBRERO"
        test_empleados_batch[4].tipo_empleado = "JUBILADO"
        test_empleados_batch[5].tipo_empleado = "PENSIONADO"
        # Los 4 restantes tendrán tipo_empleado = None (default FIJO)
        await db_session.commit()

        response = await client.get("/api/v1/admin/trabajadores-breakdown", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert "FIJO" in data
        assert "CONTRATADO" in data
        assert "OBRERO" in data
        assert "JUBILADO" in data
        assert "PENSIONADO" in data
        assert "total" in data
        assert data["FIJO"] == 6  # 2 explícitos + 4 None (default)
        assert data["CONTRATADO"] == 1
        assert data["OBRERO"] == 1
        assert data["JUBILADO"] == 1
        assert data["PENSIONADO"] == 1
        assert data["total"] == 10

    async def test_get_trabajadores_breakdown_rrhh_access(self, client: AsyncClient, auth_headers_rrhh, db_session, test_empleados_batch):
        """Test que RRHH puede acceder al breakdown."""
        response = await client.get("/api/v1/admin/trabajadores-breakdown", headers=auth_headers_rrhh)
        assert response.status_code == 200

    async def test_get_trabajadores_breakdown_empleado_forbidden(self, client: AsyncClient, auth_headers_empleado):
        """Test que empleado NO puede acceder al breakdown."""
        response = await client.get("/api/v1/admin/trabajadores-breakdown", headers=auth_headers_empleado)
        assert response.status_code == 403

    async def test_get_ultima_carga(self, client: AsyncClient, auth_headers_admin, db_session, admin_user):
        """Test obtener última carga masiva."""
        # Crear algunas cargas
        carga1 = CargaMasiva(
            archivo_original="carga_antigua.csv",
            tipo_archivo="CSV",
            estado=EstadoCarga.COMPLETADO,
            subido_por=admin_user.id,
            registros_procesados=100,
            registros_exitosos=95,
            registros_con_error=5,
        )
        carga2 = CargaMasiva(
            archivo_original="carga_reciente.xlsx",
            tipo_archivo="XLSX",
            estado=EstadoCarga.COMPLETADO,
            subido_por=admin_user.id,
            registros_procesados=216,
            registros_exitosos=216,
            registros_con_error=0,
            detalles_errores='{"empleados_creados": 108, "empleados_actualizados": 2, "recibos_creados": 216, "recibos_duplicados": 0}',
        )
        db_session.add_all([carga1, carga2])
        await db_session.commit()

        response = await client.get("/api/v1/admin/ultima-carga", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert data["archivo_original"] == "carga_reciente.xlsx"  # La más reciente
        assert data["tipo_archivo"] == "XLSX"
        assert data["estado"] == "completado"
        assert data["registros_procesados"] == 216
        assert data["empleados_creados"] == 108
        assert data["empleados_actualizados"] == 2
        assert data["recibos_creados"] == 216
        assert data["recibos_duplicados"] == 0

    async def test_get_ultima_carga_not_found(self, client: AsyncClient, auth_headers_admin):
        """Test última carga cuando no hay cargas."""
        response = await client.get("/api/v1/admin/ultima-carga", headers=auth_headers_admin)
        assert response.status_code == 404

    async def test_get_ultima_carga_rrhh_access(self, client: AsyncClient, auth_headers_rrhh, db_session, admin_user):
        """Test que RRHH puede acceder a última carga."""
        carga = CargaMasiva(
            archivo_original="test.csv",
            tipo_archivo="CSV",
            estado=EstadoCarga.COMPLETADO,
            subido_por=admin_user.id,
        )
        db_session.add(carga)
        await db_session.commit()

        response = await client.get("/api/v1/admin/ultima-carga", headers=auth_headers_rrhh)
        assert response.status_code == 200

    async def test_get_periodos_meses_cargados(self, client: AsyncClient, auth_headers_admin, test_periodos_batch):
        """Test obtener meses cargados agrupados por año/mes."""
        response = await client.get("/api/v1/admin/periodos-meses-cargados", headers=auth_headers_admin)

        assert response.status_code == 200
        data = response.json()
        assert "meses_cargados" in data
        assert isinstance(data["meses_cargados"], list)
        assert len(data["meses_cargados"]) == 12  # 12 meses creados en fixture

        # Verificar estructura de cada mes
        mes = data["meses_cargados"][0]
        assert "anio" in mes
        assert "mes" in mes
        assert "nombre" in mes
        assert "periodos" in mes
        assert "estado" in mes
        assert mes["periodos"] == 2  # 2 quincenas por mes
        # Los primeros 6 meses están ABIERTO, los últimos 6 CERRADO
        assert mes["estado"] in ["abierto", "cerrado"]

    async def test_get_periodos_meses_cargados_rrhh_access(self, client: AsyncClient, auth_headers_rrhh, test_periodos_batch):
        """Test que RRHH puede acceder a meses cargados."""
        response = await client.get("/api/v1/admin/periodos-meses-cargados", headers=auth_headers_rrhh)
        assert response.status_code == 200

    async def test_get_periodos_meses_cargados_empleado_forbidden(self, client: AsyncClient, auth_headers_empleado):
        """Test que empleado NO puede acceder a meses cargados."""
        response = await client.get("/api/v1/admin/periodos-meses-cargados", headers=auth_headers_empleado)
        assert response.status_code == 403


# Import models needed for tests
from app.models.recibo import Recibo, EstadoRecibo, ReciboDetalle
from app.models.carga import CargaMasiva, EstadoCarga
from sqlalchemy import select

if __name__ == "__main__":
    pytest.main([__file__, "-v"])