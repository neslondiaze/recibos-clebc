"""
Tests unitarios para EmpleadoService.
SOLO persistencia cruda - SIN cálculos automáticos.
"""
import pytest
from decimal import Decimal
from datetime import date, timedelta

from app.services.empleados_service import EmpleadoService
from app.schemas.empleado import EmpleadoCreate, EmpleadoUpdate
from app.models.empleado import Empleado


class TestEmpleadoServiceValidaciones:
    """Tests de validaciones del servicio."""

    @pytest.mark.asyncio
    async def test_validar_cedula_unica(self, db_session, test_empleado):
        service = EmpleadoService(db_session)
        
        # Cédula existente
        assert await service.validar_cedula_unica("12345678") is False
        
        # Cédula nueva
        assert await service.validar_cedula_unica("87654321") is True
        
        # Excluyendo el mismo empleado
        assert await service.validar_cedula_unica("12345678", exclude_id=test_empleado.id) is True

    @pytest.mark.asyncio
    async def test_validar_fechas_coherentes(self, db_session):
        service = EmpleadoService(db_session)
        
        # Fecha futura
        valido, msg = await service.validar_fechas_coherentes(date.today() + timedelta(days=1))
        assert valido is False
        assert "futura" in msg.lower()
        
        # Fecha muy antigua
        valido, msg = await service.validar_fechas_coherentes(date(1970, 1, 1))
        assert valido is False
        assert "antigua" in msg.lower()
        
        # Fecha válida
        valido, msg = await service.validar_fechas_coherentes(date(2020, 1, 1))
        assert valido is True

    @pytest.mark.asyncio
    async def test_validar_sueldos_no_negativos(self, db_session):
        service = EmpleadoService(db_session)
        
        # Valores válidos
        valido, errores = await service.validar_sueldos_no_negativos({
            "sueldo_base": 1000,
            "prima_profesionalizacion": 100,
            "prima_antiguedad": 200,
            "prima_hijo": 50,
        })
        assert valido is True
        assert errores == []
        
        # Valor negativo
        valido, errores = await service.validar_sueldos_no_negativos({
            "sueldo_base": -100,
        })
        assert valido is False
        assert any("negativo" in e for e in errores)


class TestEmpleadoServiceCRUD:
    """Tests de CRUD de empleados - SIN cálculos automáticos."""

    @pytest.mark.asyncio
    async def test_crear_empleado_sin_calcular_primas(self, db_session):
        """Crear empleado NO calcula primas - guarda lo que viene (o 0)."""
        service = EmpleadoService(db_session)
        
        data = EmpleadoCreate(
            cedula="87654321",
            nombres="María",
            apellidos="González",
            tipo_nomina="OBREROS FIJOS",
            fecha_ingreso=date(2021, 6, 1),
            sueldo_base=Decimal("800.00"),
            # No se envían primas - deben quedar en 0
        )
        
        empleado = await service.crear(data)
        
        assert empleado.id is not None
        assert empleado.cedula == "87654321"
        assert empleado.nombres == "María"
        assert empleado.apellidos == "González"
        # Primas NO calculadas automáticamente - quedan en 0 (default del schema)
        assert empleado.prima_antiguedad == 0
        assert empleado.prima_profesionalizacion == 0
        assert empleado.prima_hijo == 0

    @pytest.mark.asyncio
    async def test_crear_empleado_con_primas_explicitas(self, db_session):
        """Crear empleado con primas explícitas - guarda valores exactos."""
        service = EmpleadoService(db_session)
        
        data = EmpleadoCreate(
            cedula="87654322",
            nombres="María",
            apellidos="González",
            tipo_nomina="OBREROS FIJOS",
            fecha_ingreso=date(2021, 6, 1),
            sueldo_base=Decimal("800.00"),
            prima_profesionalizacion=Decimal("150.00"),
            prima_antiguedad=Decimal("200.00"),
            prima_hijo=Decimal("50.00"),
        )
        
        empleado = await service.crear(data)
        
        # Primas guardadas tal cual vienen
        assert empleado.prima_profesionalizacion == 150.0
        assert empleado.prima_antiguedad == 200.0
        assert empleado.prima_hijo == 50.0

    @pytest.mark.asyncio
    async def test_crear_empleado_cedula_duplicada(self, db_session, test_empleado):
        service = EmpleadoService(db_session)
        
        data = EmpleadoCreate(
            cedula="12345678",  # Ya existe
            nombres="Otro",
            apellidos="Nombre",
            tipo_nomina="ADMINISTRATIVOS",
            fecha_ingreso=date(2022, 1, 1),
        )
        
        with pytest.raises(ValueError, match="ya registrada"):
            await service.crear(data)

    @pytest.mark.asyncio
    async def test_obtener_por_id(self, db_session, test_empleado):
        service = EmpleadoService(db_session)
        
        empleado = await service.obtener_por_id(test_empleado.id)
        assert empleado is not None
        assert empleado.id == test_empleado.id
        
        # ID inexistente
        empleado = await service.obtener_por_id(99999)
        assert empleado is None

    @pytest.mark.asyncio
    async def test_obtener_por_cedula(self, db_session, test_empleado):
        service = EmpleadoService(db_session)
        
        empleado = await service.obtener_por_cedula("12345678")
        assert empleado is not None
        assert empleado.cedula == "12345678"
        
        # Cédula inexistente
        empleado = await service.obtener_por_cedula("99999999")
        assert empleado is None

    @pytest.mark.asyncio
    async def test_listar_empleados(self, db_session, test_empleado):
        service = EmpleadoService(db_session)
        
        empleados, total = await service.listar(page=1, page_size=10)
        assert total >= 1
        assert len(empleados) >= 1
        
        # Filtrar por activo
        empleados, total = await service.listar(activo=True)
        assert all(e.activo for e in empleados)

    @pytest.mark.asyncio
    async def test_actualizar_empleado_sin_recalcular_primas(self, db_session, test_empleado):
        """Actualizar empleado NO recalcula primas - solo guarda lo que viene."""
        service = EmpleadoService(db_session)
        
        # Guardar valores originales de primas
        prima_ant_original = test_empleado.prima_antiguedad
        prima_prof_original = test_empleado.prima_profesionalizacion
        prima_hijo_original = test_empleado.prima_hijo
        
        data = EmpleadoUpdate(
            cargo="Senior Analyst",
            sueldo_base=Decimal("1200.00"),
            # No se envían primas - NO deben cambiar
        )
        
        empleado = await service.actualizar(test_empleado.id, data)
        
        assert empleado.cargo == "Senior Analyst"
        assert empleado.sueldo_base == Decimal("1200.00")
        # Primas NO recalculadas - se mantienen igual
        assert empleado.prima_antiguedad == prima_ant_original
        assert empleado.prima_profesionalizacion == prima_prof_original
        assert empleado.prima_hijo == prima_hijo_original

    @pytest.mark.asyncio
    async def test_actualizar_empleado_con_primas_explicitas(self, db_session, test_empleado):
        """Actualizar empleado con primas explícitas - cambia solo las enviadas."""
        service = EmpleadoService(db_session)
        
        data = EmpleadoUpdate(
            prima_profesionalizacion=Decimal("300.00"),
            # prima_antiguedad y prima_hijo no vienen - no cambian
        )
        
        empleado = await service.actualizar(test_empleado.id, data)
        
        assert empleado.prima_profesionalizacion == 300.0
        # Las otras primas no cambian
        assert empleado.prima_antiguedad == test_empleado.prima_antiguedad
        assert empleado.prima_hijo == test_empleado.prima_hijo

    @pytest.mark.asyncio
    async def test_eliminar_empleado_sin_recibos(self, db_session):
        service = EmpleadoService(db_session)
        
        # Crear empleado sin recibos
        data = EmpleadoCreate(
            cedula="11111111",
            nombres="Test",
            apellidos="Delete",
            tipo_nomina="ADMINISTRATIVOS",
            fecha_ingreso=date(2023, 1, 1),
        )
        emp = await service.crear(data)
        
        # Eliminar (hard delete)
        result = await service.eliminar(emp.id)
        assert result is True
        
        # Verificar que no existe
        emp = await service.obtener_por_id(emp.id)
        assert emp is None


class TestEmpleadoServiceImportacion:
    """Tests de importación masiva - SIN cálculos."""

    @pytest.mark.asyncio
    async def test_importar_masiva_csv_valido(self, db_session, tmp_path):
        service = EmpleadoService(db_session)
        
        # Crear CSV temporal
        csv_content = """cedula,nombres,apellidos,tipo_nomina,fecha_ingreso,cargo,sueldo_base
11111111,Pedro,López,ADMINISTRATIVOS,2022-01-15,Analista,1000
22222222,Ana,Martínez,OBREROS FIJOS,2021-06-01,Operario,800
"""
        csv_file = tmp_path / "empleados.csv"
        csv_file.write_text(csv_content)
        
        resultados, resumen = await service.importar_masiva(str(csv_file))
        
        assert resumen["total"] == 2
        assert resumen["exitosos"] == 2
        assert resumen["fallidos"] == 0
        assert all(r.success for r in resultados)

    @pytest.mark.asyncio
    async def test_importar_masiva_con_errores(self, db_session, tmp_path, test_empleado):
        service = EmpleadoService(db_session)
        
        # CSV con cédula duplicada y datos inválidos
        csv_content = """cedula,nombres,apellidos,tipo_nomina,fecha_ingreso,sueldo_base
12345678,Duplicado,Error,ADMINISTRATIVOS,2023-01-01,1000
33333333,Negativo,Error,ADMINISTRATIVOS,2023-01-01,-500
44444444,Valido,Correcto,ADMINISTRATIVOS,2023-01-01,1000
"""
        csv_file = tmp_path / "empleados_errores.csv"
        csv_file.write_text(csv_content)
        
        resultados, resumen = await service.importar_masiva(str(csv_file))
        
        assert resumen["total"] == 3
        assert resumen["exitosos"] == 1  # Solo el válido
        assert resumen["fallidos"] == 2
        assert not resultados[0].success  # Cédula duplicada
        assert not resultados[1].success  # Sueldo negativo
        assert resultados[2].success  # Registro válido


class TestEmpleadoServiceFuzzy:
    """Tests de búsqueda fuzzy."""

    @pytest.mark.asyncio
    async def test_buscar_similares_por_cedula(self, db_session, test_empleado):
        service = EmpleadoService(db_session)
        
        # Búsqueda exacta
        resultados = await service.buscar_similares(cedula="12345678")
        assert len(resultados) == 1
        assert resultados[0][0].id == test_empleado.id
        assert resultados[0][1] == 100
        
        # Búsqueda parcial
        resultados = await service.buscar_similares(cedula="12345")
        assert len(resultados) >= 1

    @pytest.mark.asyncio
    async def test_buscar_similares_por_nombre(self, db_session, test_empleado):
        service = EmpleadoService(db_session)
        
        resultados = await service.buscar_similares(nombre="Pérez Juan")
        assert len(resultados) >= 1
        assert resultados[0][0].id == test_empleado.id
        assert resultados[0][1] > 70


class TestEmpleadoServiceCrearOActualizar:
    """Tests para upsert de empleados (para cargas masivas) - SIN cálculos."""

    @pytest.mark.asyncio
    async def test_crear_o_actualizar_nuevo_empleado_sin_calcular_primas(self, db_session):
        """Nuevos empleados: primas se guardan tal cual (0 si no vienen)."""
        service = EmpleadoService(db_session)
        
        emp, creado = await service.crear_o_actualizar(
            cedula="TEST001",
            nombres="Test",
            apellidos="Nuevo",
            tipo_nomina="ADMINISTRATIVOS",
            fecha_ingreso=date(2020, 1, 1),  # ~6 años antigüedad
            sueldo_base=Decimal("1000.00"),
            # No se envían primas
        )
        
        assert creado is True
        # Primas NO calculadas - quedan en 0
        assert emp.prima_antiguedad == 0
        assert emp.prima_profesionalizacion == 0
        assert emp.prima_hijo == 0

    @pytest.mark.asyncio
    async def test_crear_o_actualizar_nuevo_empleado_con_primas(self, db_session):
        """Nuevos empleados con primas explícitas."""
        service = EmpleadoService(db_session)
        
        emp, creado = await service.crear_o_actualizar(
            cedula="TEST002",
            nombres="Test",
            apellidos="ConPrimas",
            tipo_nomina="ADMINISTRATIVOS",
            fecha_ingreso=date(2020, 1, 1),
            sueldo_base=Decimal("1000.00"),
            prima_profesionalizacion=Decimal("250.00"),
            prima_antiguedad=Decimal("500.00"),
            prima_hijo=Decimal("100.00"),
        )
        
        assert creado is True
        assert emp.prima_profesionalizacion == 250.0
        assert emp.prima_antiguedad == 500.0
        assert emp.prima_hijo == 100.0

    @pytest.mark.asyncio
    async def test_crear_o_actualizar_existente_cambio_sueldo_NO_recalcula_primas(self, db_session):
        """Empleado existente: cambiar sueldo_base NO recalcula primas."""
        service = EmpleadoService(db_session)
        
        # Crear inicial CON primas explícitas
        emp, _ = await service.crear_o_actualizar(
            cedula="TEST003",
            nombres="Test",
            apellidos="Sueldo",
            tipo_nomina="ADMINISTRATIVOS",
            fecha_ingreso=date(2020, 1, 1),
            sueldo_base=Decimal("1000.00"),
            prima_antiguedad=Decimal("100.00"),
            prima_profesionalizacion=Decimal("200.00"),
        )
        prima_ant_original = emp.prima_antiguedad
        prima_prof_original = emp.prima_profesionalizacion
        
        # Actualizar con NUEVO sueldo (NO debe recalcular primas)
        emp, creado = await service.crear_o_actualizar(
            cedula="TEST003",
            nombres="Test",
            apellidos="Sueldo",
            tipo_nomina="ADMINISTRATIVOS",
            fecha_ingreso=date(2020, 1, 1),
            sueldo_base=Decimal("2000.00"),  # Doblado
            # No se envían primas - NO deben cambiar
        )
        assert creado is False
        # Primas NO recalculadas
        assert emp.prima_antiguedad == prima_ant_original
        assert emp.prima_profesionalizacion == prima_prof_original

    @pytest.mark.asyncio
    async def test_crear_o_actualizar_existente_cambio_fecha_ingreso_NO_recalcula_primas(self, db_session):
        """Empleado existente: cambiar fecha_ingreso NO recalcula primas."""
        service = EmpleadoService(db_session)
        
        # Crear inicial con primas explícitas
        emp, _ = await service.crear_o_actualizar(
            cedula="TEST004",
            nombres="Test",
            apellidos="Fecha",
            tipo_nomina="ADMINISTRATIVOS",
            fecha_ingreso=date(2024, 1, 1),  # ~2 años
            sueldo_base=Decimal("1000.00"),
            prima_antiguedad=Decimal("100.00"),
        )
        prima_ant_original = emp.prima_antiguedad
        
        # Actualizar con fecha más antigua (más antigüedad) - NO recalcula
        emp, creado = await service.crear_o_actualizar(
            cedula="TEST004",
            nombres="Test",
            apellidos="Fecha",
            tipo_nomina="ADMINISTRATIVOS",
            fecha_ingreso=date(2015, 1, 1),  # ~11 años
            sueldo_base=Decimal("1000.00"),
            # No se envía prima_antiguedad - NO debe cambiar
        )
        assert creado is False
        assert emp.prima_antiguedad == prima_ant_original  # No cambia

    @pytest.mark.asyncio
    async def test_crear_o_actualizar_existente_solo_cargo_no_toca_primas(self, db_session):
        """Empleado existente: cambiar solo cargo NO toca primas."""
        service = EmpleadoService(db_session)
        
        emp, _ = await service.crear_o_actualizar(
            cedula="TEST005",
            nombres="Test",
            apellidos="Cargo",
            tipo_nomina="ADMINISTRATIVOS",
            fecha_ingreso=date(2020, 1, 1),
            sueldo_base=Decimal("1000.00"),
            prima_antiguedad=Decimal("100.00"),
            prima_profesionalizacion=Decimal("200.00"),
            cargo="Cargo Original",
        )
        prima_ant_original = emp.prima_antiguedad
        prima_prof_original = emp.prima_profesionalizacion
        
        # Actualizar solo cargo
        emp, creado = await service.crear_o_actualizar(
            cedula="TEST005",
            nombres="Test",
            apellidos="Cargo",
            tipo_nomina="ADMINISTRATIVOS",
            fecha_ingreso=date(2020, 1, 1),
            sueldo_base=Decimal("1000.00"),
            cargo="Nuevo Cargo",
        )
        assert creado is False
        assert emp.prima_antiguedad == prima_ant_original
        assert emp.prima_profesionalizacion == prima_prof_original
        assert emp.cargo == "Nuevo Cargo"

    @pytest.mark.asyncio
    async def test_crear_o_actualizar_prima_hijo_solo_si_explicita(self, db_session):
        """prima_hijo solo se actualiza si viene explícitamente en parámetros."""
        service = EmpleadoService(db_session)
        
        emp, _ = await service.crear_o_actualizar(
            cedula="TEST006",
            nombres="Test",
            apellidos="Hijo",
            tipo_nomina="ADMINISTRATIVOS",
            fecha_ingreso=date(2020, 1, 1),
            sueldo_base=Decimal("1000.00"),
            prima_hijo=Decimal("100.00"),  # Explícita
        )
        assert emp.prima_hijo == 100.0
        
        # Actualizar SIN prima_hijo (no debe tocarla)
        emp, _ = await service.crear_o_actualizar(
            cedula="TEST006",
            nombres="Test",
            apellidos="Hijo",
            tipo_nomina="ADMINISTRATIVOS",
            fecha_ingreso=date(2020, 1, 1),
            sueldo_base=Decimal("1000.00"),
            # prima_hijo=None (no viene)
        )
        assert emp.prima_hijo == 100.0  # Se mantiene
        
        # Actualizar CON prima_hijo explícita (debe cambiar)
        emp, _ = await service.crear_o_actualizar(
            cedula="TEST006",
            nombres="Test",
            apellidos="Hijo",
            tipo_nomina="ADMINISTRATIVOS",
            fecha_ingreso=date(2020, 1, 1),
            sueldo_base=Decimal("1000.00"),
            prima_hijo=Decimal("200.00"),
        )
        assert emp.prima_hijo == 200.0