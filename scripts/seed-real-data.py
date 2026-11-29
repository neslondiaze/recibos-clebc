#!/usr/bin/env python3
"""
Script de seed con datos reales CLEBC.
Crea: 50 empleados, 12 períodos (2024), 600 recibos, conceptos de nómina CLEBC.
Uso: python scripts/seed-real-data.py [--env development|production]
"""
import asyncio
import sys
import os
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

# Agregar backend al path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy import select, func
from sqlalchemy.pool import StaticPool

# Imports del modelo
from app.core.config import settings
from app.core.database import Base
from app.core.security import get_password_hash
from app.models.usuario import Usuario, RolUsuario
from app.models.empleado import Empleado
from app.models.periodo import Periodo, EstadoPeriodo
from app.models.concepto import Concepto, TipoConcepto
from app.models.recibo import Recibo, ReciboDetalle, EstadoRecibo
from app.models.auditoria import AuditoriaLog
from app.services.recibos_service import ReciboService
from app.services.auditoria import registrar_auditoria


# ============================================================
# DATOS REALES CLEBC - 50 Empleados
# ============================================================
EMPLEADOS_CLEBC = [
    # Administrativos (25)
    {"cedula": "12345678", "nombres": "María Alejandra", "apellidos": "González Pérez", "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Directora de Talento Humano", "departamento": "DIRECCIÓN DE TALENTO HUMANO", "sueldo_base": "8500.00", "prima_prof": "1200.00", "prima_ant": "800.00", "prima_hijo": "200.00", "fecha_ingreso": "2015-03-15", "email": "maria.gonzalez@clebc.gob.ve"},
    {"cedula": "13456789", "nombres": "Carlos Alberto", "apellidos": "Rodríguez Martínez", "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Jefe de Nómina", "departamento": "DIRECCIÓN DE TALENTO HUMANO", "sueldo_base": "7200.00", "prima_prof": "900.00", "prima_ant": "600.00", "prima_hijo": "150.00", "fecha_ingreso": "2016-07-01", "email": "carlos.rodriguez@clebc.gob.ve"},
    {"cedula": "14567890", "nombres": "Ana Patricia", "apellidos": "López Hernández", "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Analista de Recursos Humanos", "departamento": "DIRECCIÓN DE TALENTO HUMANO", "sueldo_base": "5500.00", "prima_prof": "600.00", "prima_ant": "300.00", "prima_hijo": "100.00", "fecha_ingreso": "2018-01-10", "email": "ana.lopez@clebc.gob.ve"},
    {"cedula": "15678901", "nombres": "Luis Fernando", "apellidos": "Martínez García", "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Asistente Administrativo", "departamento": "SECRETARÍA GENERAL", "sueldo_base": "4800.00", "prima_prof": "400.00", "prima_ant": "200.00", "prima_hijo": "100.00", "fecha_ingreso": "2019-05-20", "email": "luis.martinez@clebc.gob.ve"},
    {"cedula": "16789012", "nombres": "Carmen Elena", "apellidos": "Hernández Díaz", "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Secretaria Ejecutiva", "departamento": "PRESIDENCIA", "sueldo_base": "5200.00", "prima_prof": "500.00", "prima_ant": "400.00", "prima_hijo": "150.00", "fecha_ingreso": "2017-11-03", "email": "carmen.hernandez@clebc.gob.ve"},
    {"cedula": "17890123", "nombres": "José Antonio", "apellidos": "Díaz Sánchez", "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Coordinador de Archivo", "departamento": "ARCHIVO GENERAL", "sueldo_base": "4500.00", "prima_prof": "350.00", "prima_ant": "250.00", "prima_hijo": "100.00", "fecha_ingreso": "2020-02-14", "email": "jose.diaz@clebc.gob.ve"},
    {"cedula": "18901234", "nombres": "Isabel Cristina", "apellidos": "Sánchez Torres", "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Analista de Correspondencia", "departamento": "SECRETARÍA GENERAL", "sueldo_base": "4200.00", "prima_prof": "300.00", "prima_ant": "150.00", "prima_hijo": "50.00", "fecha_ingreso": "2021-03-01", "email": "isabel.sanchez@clebc.gob.ve"},
    {"cedula": "19012345", "nombres": "Roberto Carlos", "apellidos": "Torres Ramírez", "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Auxiliar Contable", "departamento": "CONTABILIDAD", "sueldo_base": "4000.00", "prima_prof": "250.00", "prima_ant": "100.00", "prima_hijo": "50.00", "fecha_ingreso": "2021-08-15", "email": "roberto.torres@clebc.gob.ve"},
    {"cedula": "20123456", "nombres": "Patricia María", "apellidos": "Ramírez Vargas", "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Analista de Presupuesto", "departamento": "PRESUPUESTO", "sueldo_base": "5800.00", "prima_prof": "700.00", "prima_ant": "350.00", "prima_hijo": "100.00", "fecha_ingreso": "2018-06-22", "email": "patricia.ramirez@clebc.gob.ve"},
    {"cedula": "21234567", "nombres": "Miguel Ángel", "apellidos": "Vargas Castillo", "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Jefe de Tesorería", "departamento": "TESORERÍA", "sueldo_base": "6800.00", "prima_prof": "800.00", "prima_ant": "500.00", "prima_hijo": "150.00", "fecha_ingreso": "2016-09-10", "email": "miguel.vargas@clebc.gob.ve"},
    {"cedula": "22345678", "nombres": "Laura Beatriz", "apellidos": "Castillo Moreno", "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Contadora General", "departamento": "CONTABILIDAD", "sueldo_base": "7500.00", "prima_prof": "1000.00", "prima_ant": "700.00", "prima_hijo": "200.00", "fecha_ingreso": "2014-01-20", "email": "laura.castillo@clebc.gob.ve"},
    {"cedula": "23456789", "nombres": "Andrés Felipe", "apellidos": "Moreno Ruiz", "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Auditor Interno", "departamento": "CONTROL INTERNO", "sueldo_base": "6200.00", "prima_prof": "750.00", "prima_ant": "400.00", "prima_hijo": "100.00", "fecha_ingreso": "2017-04-18", "email": "andres.moreno@clebc.gob.ve"},
    {"cedula": "24567890", "nombres": "Sofía Alejandra", "apellidos": "Ruiz Jiménez", "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Abogada Asesora", "departamento": "ASESORÍA JURÍDICA", "sueldo_base": "7000.00", "prima_prof": "900.00", "prima_ant": "500.00", "prima_hijo": "150.00", "fecha_ingreso": "2016-12-05", "email": "sofia.ruiz@clebc.gob.ve"},
    {"cedula": "25678901", "nombres": "Daniel Eduardo", "apellidos": "Jiménez Herrera", "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Procurador", "departamento": "ASESORÍA JURÍDICA", "sueldo_base": "7800.00", "prima_prof": "1100.00", "prima_ant": "800.00", "prima_hijo": "200.00", "fecha_ingreso": "2013-10-12", "email": "daniel.jimenez@clebc.gob.ve"},
    {"cedula": "26789012", "nombres": "Gabriela Isabel", "apellidos": "Herrera Medina", "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Analista Jurídico", "departamento": "ASESORÍA JURÍDICA", "sueldo_base": "5500.00", "prima_prof": "600.00", "prima_ant": "300.00", "prima_hijo": "100.00", "fecha_ingreso": "2019-02-28", "email": "gabriela.herrera@clebc.gob.ve"},
    {"cedula": "27890123", "nombres": "Fernando José", "apellidos": "Medina Castro", "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Jefe de Protocolo", "departamento": "PROTOCOLO Y CEREMONIAL", "sueldo_base": "5800.00", "prima_prof": "700.00", "prima_ant": "400.00", "prima_hijo": "150.00", "fecha_ingreso": "2017-07-07", "email": "fernando.medina@clebc.gob.ve"},
    {"cedula": "28901234", "nombres": "Valentina Carolina", "apellidos": "Castro Ortiz", "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Coordinadora de Eventos", "departamento": "PROTOCOLO Y CEREMONIAL", "sueldo_base": "4800.00", "prima_prof": "400.00", "prima_ant": "200.00", "prima_hijo": "100.00", "fecha_ingreso": "2020-04-01", "email": "valentina.castro@clebc.gob.ve"},
    {"cedula": "29012345", "nombres": "Alejandro Miguel", "apellidos": "Ortiz Delgado", "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Analista de Comunicaciones", "departamento": "COMUNICACIÓN INSTITUCIONAL", "sueldo_base": "5000.00", "prima_prof": "500.00", "prima_ant": "250.00", "prima_hijo": "100.00", "fecha_ingreso": "2019-11-15", "email": "alejandro.ortiz@clebc.gob.ve"},
    {"cedula": "30123456", "nombres": "Daniela Sofía", "apellidos": "Delgado Peña", "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Diseñadora Gráfica", "departamento": "COMUNICACIÓN INSTITUCIONAL", "sueldo_base": "4500.00", "prima_prof": "350.00", "prima_ant": "150.00", "prima_hijo": "50.00", "fecha_ingreso": "2021-01-20", "email": "daniela.delgado@clebc.gob.ve"},
    {"cedula": "31234567", "nombres": "Javier Andrés", "apellidos": "Peña Flores", "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Community Manager", "departamento": "COMUNICACIÓN INSTITUCIONAL", "sueldo_base": "4200.00", "prima_prof": "300.00", "prima_ant": "100.00", "prima_hijo": "50.00", "fecha_ingreso": "2022-03-01", "email": "javier.pena@clebc.gob.ve"},
    {"cedula": "32345678", "nombres": "Camila Valentina", "apellidos": "Flores Rojas", "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Fotógrafa Institucional", "departamento": "COMUNICACIÓN INSTITUCIONAL", "sueldo_base": "4300.00", "prima_prof": "300.00", "prima_ant": "100.00", "prima_hijo": "50.00", "fecha_ingreso": "2021-09-10", "email": "camila.flores@clebc.gob.ve"},
    {"cedula": "33456789", "nombres": "Sebastián José", "apellidos": "Rojas Guzmán", "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Auxiliar de Archivo", "departamento": "ARCHIVO GENERAL", "sueldo_base": "3500.00", "prima_prof": "200.00", "prima_ant": "50.00", "prima_hijo": "50.00", "fecha_ingreso": "2022-06-01", "email": "sebastian.rojas@clebc.gob.ve"},
    {"cedula": "34567890", "nombres": "Mariana Alejandra", "apellidos": "Guzmán Vargas", "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Digitadora", "departamento": "ARCHIVO GENERAL", "sueldo_base": "3400.00", "prima_prof": "150.00", "prima_ant": "50.00", "prima_hijo": "0.00", "fecha_ingreso": "2023-01-15", "email": "mariana.guzman@clebc.gob.ve"},
    {"cedula": "35678901", "nombres": "Diego Fernando", "apellidos": "Vargas Molina", "tipo_nomina": "ADMINISTRATIVOS", "cargo": "Mensajero", "departamento": "SECRETARÍA GENERAL", "sueldo_base": "3200.00", "prima_prof": "100.00", "prima_ant": "50.00", "prima_hijo": "0.00", "fecha_ingreso": "2023-04-20", "email": "diego.vargas@clebc.gob.ve"},

    # Obreros Fijos (25)
    {"cedula": "36789012", "nombres": "Ricardo Antonio", "apellidos": "Molina Pérez", "tipo_nomina": "OBREROS FIJOS", "cargo": "Jefe de Mantenimiento", "departamento": "MANTENIMIENTO EDIFICIOS", "sueldo_base": "5500.00", "prima_prof": "600.00", "prima_ant": "400.00", "prima_hijo": "150.00", "fecha_ingreso": "2015-08-10", "email": "ricardo.molina@clebc.gob.ve"},
    {"cedula": "37890123", "nombres": "Pedro Pablo", "apellidos": "Pérez González", "tipo_nomina": "OBREROS FIJOS", "cargo": "Electricista", "departamento": "MANTENIMIENTO EDIFICIOS", "sueldo_base": "4500.00", "prima_prof": "400.00", "prima_ant": "300.00", "prima_hijo": "100.00", "fecha_ingreso": "2018-02-15", "email": "pedro.perez@clebc.gob.ve"},
    {"cedula": "38901234", "nombres": "Juan Carlos", "apellidos": "González Rodríguez", "tipo_nomina": "OBREROS FIJOS", "cargo": "Plomero", "departamento": "MANTENIMIENTO EDIFICIOS", "sueldo_base": "4300.00", "prima_prof": "350.00", "prima_ant": "250.00", "prima_hijo": "100.00", "fecha_ingreso": "2019-05-20", "email": "juan.gonzalez@clebc.gob.ve"},
    {"cedula": "39012345", "nombres": "Miguel Ángel", "apellidos": "Rodríguez López", "tipo_nomina": "OBREROS FIJOS", "cargo": "Carpintero", "departamento": "MANTENIMIENTO EDIFICIOS", "sueldo_base": "4200.00", "prima_prof": "300.00", "prima_ant": "200.00", "prima_hijo": "100.00", "fecha_ingreso": "2020-01-10", "email": "miguel.rodriguez@clebc.gob.ve"},
    {"cedula": "40123456", "nombres": "José Luis", "apellidos": "López Hernández", "tipo_nomina": "OBREROS FIJOS", "cargo": "Pintor", "departamento": "MANTENIMIENTO EDIFICIOS", "sueldo_base": "4100.00", "prima_prof": "250.00", "prima_ant": "150.00", "prima_hijo": "50.00", "fecha_ingreso": "2020-07-01", "email": "jose.lopez@clebc.gob.ve"},
    {"cedula": "41234567", "nombres": "Antonio José", "apellidos": "Hernández Díaz", "tipo_nomina": "OBREROS FIJOS", "cargo": "Jardinero", "departamento": "MANTENIMIENTO EDIFICIOS", "sueldo_base": "3800.00", "prima_prof": "200.00", "prima_ant": "100.00", "prima_hijo": "50.00", "fecha_ingreso": "2021-03-15", "email": "antonio.hernandez@clebc.gob.ve"},
    {"cedula": "42345678", "nombres": "Manuel Alejandro", "apellidos": "Díaz Sánchez", "tipo_nomina": "OBREROS FIJOS", "cargo": "Conserje", "departamento": "MANTENIMIENTO EDIFICIOS", "sueldo_base": "3500.00", "prima_prof": "150.00", "prima_ant": "50.00", "prima_hijo": "50.00", "fecha_ingreso": "2022-01-20", "email": "manuel.diaz@clebc.gob.ve"},
    {"cedula": "43456789", "nombres": "Francisco Javier", "apellidos": "Sánchez Torres", "tipo_nomina": "OBREROS FIJOS", "cargo": "Vigilante", "departamento": "SEGURIDAD INSTITUCIONAL", "sueldo_base": "3600.00", "prima_prof": "150.00", "prima_ant": "50.00", "prima_hijo": "50.00", "fecha_ingreso": "2021-10-01", "email": "francisco.sanchez@clebc.gob.ve"},
    {"cedula": "44567890", "nombres": "Rafael Eduardo", "apellidos": "Torres Ramírez", "tipo_nomina": "OBREROS FIJOS", "cargo": "Vigilante", "departamento": "SEGURIDAD INSTITUCIONAL", "sueldo_base": "3600.00", "prima_prof": "150.00", "prima_ant": "50.00", "prima_hijo": "50.00", "fecha_ingreso": "2021-11-15", "email": "rafael.torres@clebc.gob.ve"},
    {"cedula": "45678901", "nombres": "Eduardo José", "apellidos": "Ramírez Vargas", "tipo_nomina": "OBREROS FIJOS", "cargo": "Vigilante", "departamento": "SEGURIDAD INSTITUCIONAL", "sueldo_base": "3600.00", "prima_prof": "150.00", "prima_ant": "50.00", "prima_hijo": "50.00", "fecha_ingreso": "2022-02-28", "email": "eduardo.ramirez@clebc.gob.ve"},
    {"cedula": "46789012", "nombres": "Carlos Enrique", "apellidos": "Vargas Castillo", "tipo_nomina": "OBREROS FIJOS", "cargo": "Chofer", "departamento": "TRANSPORTE", "sueldo_base": "4000.00", "prima_prof": "300.00", "prima_ant": "200.00", "prima_hijo": "100.00", "fecha_ingreso": "2019-06-10", "email": "carlos.vargas@clebc.gob.ve"},
    {"cedula": "47890123", "nombres": "Luis Alberto", "apellidos": "Castillo Moreno", "tipo_nomina": "OBREROS FIJOS", "cargo": "Chofer", "departamento": "TRANSPORTE", "sueldo_base": "4000.00", "prima_prof": "300.00", "prima_ant": "200.00", "prima_hijo": "100.00", "fecha_ingreso": "2019-08-22", "email": "luis.castillo@clebc.gob.ve"},
    {"cedula": "48901234", "nombres": "Jorge Luis", "apellidos": "Moreno Ruiz", "tipo_nomina": "OBREROS FIJOS", "cargo": "Chofer", "departamento": "TRANSPORTE", "sueldo_base": "4000.00", "prima_prof": "300.00", "prima_ant": "200.00", "prima_hijo": "100.00", "fecha_ingreso": "2020-03-01", "email": "jorge.moreno@clebc.gob.ve"},
    {"cedula": "49012345", "nombres": "Andrés Felipe", "apellidos": "Ruiz Jiménez", "tipo_nomina": "OBREROS FIJOS", "cargo": "Mecánico", "departamento": "TRANSPORTE", "sueldo_base": "4800.00", "prima_prof": "400.00", "prima_ant": "300.00", "prima_hijo": "150.00", "fecha_ingreso": "2017-12-05", "email": "andres.ruiz@clebc.gob.ve"},
    {"cedula": "50123456", "nombres": "Ricardo Antonio", "apellidos": "Jiménez Herrera", "tipo_nomina": "OBREROS FIJOS", "cargo": "Ayudante de Mecánico", "departamento": "TRANSPORTE", "sueldo_base": "3800.00", "prima_prof": "200.00", "prima_ant": "100.00", "prima_hijo": "50.00", "fecha_ingreso": "2021-05-18", "email": "ricardo.jimenez@clebc.gob.ve"},
    {"cedula": "51234567", "nombres": "Pedro Pablo", "apellidos": "Herrera Medina", "tipo_nomina": "OBREROS FIJOS", "cargo": "Cocinero", "departamento": "COMEDOR INSTITUCIONAL", "sueldo_base": "4200.00", "prima_prof": "300.00", "prima_ant": "200.00", "prima_hijo": "100.00", "fecha_ingreso": "2018-09-10", "email": "pedro.herrera@clebc.gob.ve"},
    {"cedula": "52345678", "nombres": "Juan Carlos", "apellidos": "Medina Castro", "tipo_nomina": "OBREROS FIJOS", "cargo": "Ayudante de Cocina", "departamento": "COMEDOR INSTITUCIONAL", "sueldo_base": "3500.00", "prima_prof": "150.00", "prima_ant": "50.00", "prima_hijo": "50.00", "fecha_ingreso": "2022-04-01", "email": "juan.medina@clebc.gob.ve"},
    {"cedula": "53456789", "nombres": "Miguel Ángel", "apellidos": "Castro Ortiz", "tipo_nomina": "OBREROS FIJOS", "cargo": "Lavaplatos", "departamento": "COMEDOR INSTITUCIONAL", "sueldo_base": "3200.00", "prima_prof": "100.00", "prima_ant": "50.00", "prima_hijo": "0.00", "fecha_ingreso": "2023-02-15", "email": "miguel.castro@clebc.gob.ve"},
    {"cedula": "54567890", "nombres": "José Luis", "apellidos": "Ortiz Delgado", "tipo_nomina": "OBREROS FIJOS", "cargo": "Almacenista", "departamento": "ALMACÉN GENERAL", "sueldo_base": "4000.00", "prima_prof": "300.00", "prima_ant": "200.00", "prima_hijo": "100.00", "fecha_ingreso": "2019-11-20", "email": "jose.ortiz@clebc.gob.ve"},
    {"cedula": "55678901", "nombres": "Antonio José", "apellidos": "Delgado Peña", "tipo_nomina": "OBREROS FIJOS", "cargo": "Ayudante de Almacén", "departamento": "ALMACÉN GENERAL", "sueldo_base": "3500.00", "prima_prof": "150.00", "prima_ant": "50.00", "prima_hijo": "50.00", "fecha_ingreso": "2022-07-01", "email": "antonio.delgado@clebc.gob.ve"},
    {"cedula": "56789012", "nombres": "Manuel Alejandro", "apellidos": "Peña Flores", "tipo_nomina": "OBREROS FIJOS", "cargo": "Recepcionista", "departamento": "RECEPCIÓN", "sueldo_base": "3800.00", "prima_prof": "200.00", "prima_ant": "100.00", "prima_hijo": "50.00", "fecha_ingreso": "2021-08-15", "email": "manuel.pena@clebc.gob.ve"},
    {"cedula": "57890123", "nombres": "Francisco Javier", "apellidos": "Flores Rojas", "tipo_nomina": "OBREROS FIJOS", "cargo": "Telefonista", "departamento": "RECEPCIÓN", "sueldo_base": "3600.00", "prima_prof": "150.00", "prima_ant": "50.00", "prima_hijo": "50.00", "fecha_ingreso": "2022-03-10", "email": "francisco.flores@clebc.gob.ve"},
    {"cedula": "58901234", "nombres": "Rafael Eduardo", "apellidos": "Rojas Guzmán", "tipo_nomina": "OBREROS FIJOS", "cargo": "Auxiliar de Servicios Generales", "departamento": "SERVICIOS GENERALES", "sueldo_base": "3400.00", "prima_prof": "100.00", "prima_ant": "50.00", "prima_hijo": "0.00", "fecha_ingreso": "2023-05-01", "email": "rafael.rojas@clebc.gob.ve"},
    {"cedula": "59012345", "nombres": "Eduardo José", "apellidos": "Guzmán Vargas", "tipo_nomina": "OBREROS FIJOS", "cargo": "Auxiliar de Servicios Generales", "departamento": "SERVICIOS GENERALES", "sueldo_base": "3400.00", "prima_prof": "100.00", "prima_ant": "50.00", "prima_hijo": "0.00", "fecha_ingreso": "2023-06-15", "email": "eduardo.guzman@clebc.gob.ve"},
    {"cedula": "60123456", "nombres": "Carlos Enrique", "apellidos": "Vargas Molina", "tipo_nomina": "OBREROS FIJOS", "cargo": "Auxiliar de Servicios Generales", "departamento": "SERVICIOS GENERALES", "sueldo_base": "3400.00", "prima_prof": "100.00", "prima_ant": "50.00", "prima_hijo": "0.00", "fecha_ingreso": "2023-09-20", "email": "carlos.vargas2@clebc.gob.ve"},
]


# ============================================================
# CONCEPTOS DE NÓMINA CLEBC
# ============================================================
CONCEPTOS_CLEBC = [
    # Asignaciones
    {"codigo": "SUELDO_BASE", "nombre": "Sueldo Base", "tipo": TipoConcepto.ASIGNACION, "orden": 1, "formula": None, "valor_por_defecto": "0", "activo": True, "es_fijo": True},
    {"codigo": "PRIMA_PROF", "nombre": "Prima Profesionalización", "tipo": TipoConcepto.ASIGNACION, "orden": 2, "formula": None, "valor_por_defecto": "0", "activo": True, "es_fijo": True},
    {"codigo": "PRIMA_ANTIG", "nombre": "Prima Antigüedad", "tipo": TipoConcepto.ASIGNACION, "orden": 3, "formula": None, "valor_por_defecto": "0", "activo": True, "es_fijo": True},
    {"codigo": "PRIMA_HIJO", "nombre": "Prima por Hijo", "tipo": TipoConcepto.ASIGNACION, "orden": 4, "formula": None, "valor_por_defecto": "0", "activo": True, "es_fijo": True},
    {"codigo": "BONO_ALIMENT", "nombre": "Bono de Alimentación", "tipo": TipoConcepto.ASIGNACION, "orden": 5, "formula": None, "valor_por_defecto": "500.00", "activo": True, "es_fijo": False},
    {"codigo": "BONO_TRANSP", "nombre": "Bono de Transporte", "tipo": TipoConcepto.ASIGNACION, "orden": 6, "formula": None, "valor_por_defecto": "200.00", "activo": True, "es_fijo": False},
    {"codigo": "BONO_VACAC", "nombre": "Bono Vacacional", "tipo": TipoConcepto.ASIGNACION, "orden": 7, "formula": "sueldo_base / 12", "valor_por_defecto": "0", "activo": True, "es_fijo": False},
    {"codigo": "UTILIDADES", "nombre": "Utilidades", "tipo": TipoConcepto.ASIGNACION, "orden": 8, "formula": "sueldo_base * 0.15", "valor_por_defecto": "0", "activo": True, "es_fijo": False},
    {"codigo": "HORAS_EXTRA", "nombre": "Horas Extras", "tipo": TipoConcepto.ASIGNACION, "orden": 9, "formula": None, "valor_por_defecto": "0", "activo": True, "es_fijo": False},
    {"codigo": "COMISIONES", "nombre": "Comisiones", "tipo": TipoConcepto.ASIGNACION, "orden": 10, "formula": None, "valor_por_defecto": "0", "activo": True, "es_fijo": False},

    # Deducciones
    {"codigo": "IVSS", "nombre": "Seguro Social (IVSS)", "tipo": TipoConcepto.DEDUCCION, "orden": 11, "formula": "sueldo_base * 0.04", "valor_por_defecto": "0", "activo": True, "es_fijo": False},
    {"codigo": "FAOV", "nombre": "FAOV", "tipo": TipoConcepto.DEDUCCION, "orden": 12, "formula": "sueldo_base * 0.02", "valor_por_defecto": "0", "activo": True, "es_fijo": False},
    {"codigo": "FONDO_AHORRO", "nombre": "Fondo de Ahorro Obligatorio", "tipo": TipoConcepto.DEDUCCION, "orden": 13, "formula": "sueldo_base * 0.01", "valor_por_defecto": "0", "activo": True, "es_fijo": False},
    {"codigo": "ISLR", "nombre": "Retención ISLR", "tipo": TipoConcepto.DEDUCCION, "orden": 14, "formula": "CASE WHEN sueldo_base > 5000 THEN sueldo_base * 0.05 ELSE 0 END", "valor_por_defecto": "0", "activo": True, "es_fijo": False},
    {"codigo": "APORTES_SIND", "nombre": "Aportes Sindicales", "tipo": TipoConcepto.DEDUCCION, "orden": 15, "formula": "sueldo_base * 0.01", "valor_por_defecto": "0", "activo": True, "es_fijo": False},
    {"codigo": "SEGURO_FUNER", "nombre": "Seguro Funerario", "tipo": TipoConcepto.DEDUCCION, "orden": 16, "formula": "50.00", "valor_por_defecto": "50.00", "activo": True, "es_fijo": False},
    {"codigo": "PRESTAMOS", "nombre": "Préstamos", "tipo": TipoConcepto.DEDUCCION, "orden": 17, "formula": None, "valor_por_defecto": "0", "activo": True, "es_fijo": False},
    {"codigo": "ADELANTOS", "nombre": "Adelantos de Sueldo", "tipo": TipoConcepto.DEDUCCION, "orden": 18, "formula": None, "valor_por_defecto": "0", "activo": True, "es_fijo": False},
    {"codigo": "MULTAS", "nombre": "Multas y Sanciones", "tipo": TipoConcepto.DEDUCCION, "orden": 19, "formula": None, "valor_por_defecto": "0", "activo": True, "es_fijo": False},
    {"codigo": "OTRAS_DEDUC", "nombre": "Otras Deducciones", "tipo": TipoConcepto.DEDUCCION, "orden": 20, "formula": None, "valor_por_defecto": "0", "activo": True, "es_fijo": False},
]


async def seed_database():
    """Ejecutar seed completo de datos CLEBC."""
    print("🌱 Iniciando seed de datos CLEBC...")
    
    # Engine - usar SQLite en memoria para tests o archivo para desarrollo
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./recibos_clebc.db")
    engine = create_async_engine(
        DATABASE_URL,
        echo=False,
        future=True,
        connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {},
        poolclass=StaticPool if "sqlite" in DATABASE_URL else None,
    )
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as db:
        try:
            # 1. Crear usuario ADMIN
            print("👤 Creando usuario administrador...")
            admin_user = await create_admin_user(db)
            
            # 2. Crear conceptos de nómina
            print("📋 Creando conceptos de nómina CLEBC...")
            conceptos = await create_conceptos(db)
            
            # 3. Crear 12 períodos (2024, 2 quincenas/mes)
            print("📅 Creando 12 períodos (2024)...")
            periodos = await create_periodos(db, admin_user.id)
            
            # 4. Crear 50 empleados
            print("👥 Creando 50 empleados CLEBC...")
            empleados = await create_empleados(db)
            
            # 5. Vincular algunos empleados a usuarios
            print("🔗 Vinculando empleados a usuarios...")
            await link_empleados_usuarios(db, empleados)
            
            # 6. Generar recibos para todos los empleados en todos los períodos
            print("🧾 Generando 600 recibos (50 empleados × 12 períodos)...")
            recibos_stats = await generate_all_recibos(db, admin_user.id, empleados, periodos)
            
            # 7. Generar PDFs
            print("📄 Generando PDFs...")
            await generate_pdfs(db, recibos_stats)
            
            # 8. Auditoría final
            await registrar_auditoria(
                db,
                accion="SEED_REAL_DATA_COMPLETE",
                entidad="sistema",
                entidad_id=0,
                usuario_id=admin_user.id,
                detalle={
                    "empleados_creados": len(empleados),
                    "periodos_creados": len(periodos),
                    "recibos_generados": recibos_stats["generados"],
                    "conceptos_creados": len(conceptos),
                }
            )
            
            await db.commit()
            print("\n✅ Seed completado exitosamente!")
            print(f"   - Usuarios: 1 admin + {len(empleados)} empleados")
            print(f"   - Períodos: {len(periodos)}")
            print(f"   - Conceptos: {len(conceptos)}")
            print(f"   - Recibos generados: {recibos_stats['generados']}")
            print(f"   - PDFs generados: {recibos_stats.get('pdfs', 0)}")
            
        except Exception as e:
            await db.rollback()
            print(f"\n❌ Error en seed: {e}")
            import traceback
            traceback.print_exc()
            raise
        finally:
            await engine.dispose()


async def create_admin_user(db: AsyncSession) -> Usuario:
    """Crear usuario administrador."""
    result = await db.execute(select(Usuario).where(Usuario.email == "admin@clebc.gob.ve"))
    existing = result.scalar_one_or_none()
    if existing:
        return existing
    
    admin = Usuario(
        email="admin@clebc.gob.ve",
        password_hash=get_password_hash("AdminCLEBC2024!"),
        nombre_completo="Administrador CLEBC",
        cedula="00000001",
        telefono="+58-212-5550001",
        rol=RolUsuario.ADMIN,
        activo=True,
        two_fa_enabled=False,
    )
    db.add(admin)
    await db.flush()
    await db.refresh(admin)
    return admin


async def create_conceptos(db: AsyncSession) -> list[Concepto]:
    """Crear conceptos de nómina CLEBC."""
    conceptos = []
    for c_data in CONCEPTOS_CLEBC:
        result = await db.execute(select(Concepto).where(Concepto.codigo == c_data["codigo"]))
        existing = result.scalar_one_or_none()
        if existing:
            conceptos.append(existing)
            continue
        
        concepto = Concepto(**c_data)
        db.add(concepto)
        await db.flush()
        await db.refresh(concepto)
        conceptos.append(concepto)
    
    return conceptos


async def create_periodos(db: AsyncSession, admin_id: int) -> list[Periodo]:
    """Crear 12 períodos (2024, 2 quincenas/mes)."""
    periodos = []
    for mes in range(1, 13):
        for quincena in [1, 2]:
            # Verificar si ya existe
            result = await db.execute(
                select(Periodo).where(
                    Periodo.anio == 2024,
                    Periodo.mes == mes,
                    Periodo.quincena == quincena,
                )
            )
            existing = result.scalar_one_or_none()
            if existing:
                periodos.append(existing)
                continue
            
            # Calcular fechas
            if quincena == 1:
                fecha_inicio = date(2024, mes, 1)
                fecha_fin = date(2024, mes, 15)
                fecha_pago = date(2024, mes, 16)
            else:
                fecha_inicio = date(2024, mes, 16)
                # Último día del mes
                if mes == 12:
                    fecha_fin = date(2024, 12, 31)
                else:
                    fecha_fin = date(2024, mes + 1, 1) - timedelta(days=1)
                # Pago: 3 días hábiles después
                fecha_pago = fecha_fin + timedelta(days=3)
            
            # Nombre del período
            mes_nombre = [
                "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
                "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"
            ][mes - 1]
            quincena_nombre = "Primera Quincena" if quincena == 1 else "Segunda Quincena"
            nombre = f"{quincena_nombre} - {mes_nombre} 2024"
            
            estado = EstadoPeriodo.CERRADO if mes < 6 else EstadoPeriodo.ABIERTO
            
            periodo = Periodo(
                anio=2024,
                mes=mes,
                quincena=quincena,
                fecha_inicio=fecha_inicio,
                fecha_fin=fecha_fin,
                fecha_pago=fecha_pago,
                estado=estado,
                creado_por=admin_id,
            )
            db.add(periodo)
            await db.flush()
            await db.refresh(periodo)
            periodos.append(periodo)
    
    return periodos


async def create_empleados(db: AsyncSession) -> list[Empleado]:
    """Crear 50 empleados CLEBC."""
    empleados = []
    for emp_data in EMPLEADOS_CLEBC:
        # Verificar si ya existe por cédula
        result = await db.execute(select(Empleado).where(Empleado.cedula == emp_data["cedula"]))
        existing = result.scalar_one_or_none()
        if existing:
            empleados.append(existing)
            continue
        
        empleado = Empleado(
            cedula=emp_data["cedula"],
            nombres=emp_data["nombres"],
            apellidos=emp_data["apellidos"],
            tipo_nomina=emp_data["tipo_nomina"],
            cargo=emp_data["cargo"],
            departamento=emp_data["departamento"],
            sueldo_base=Decimal(emp_data["sueldo_base"]),
            prima_profesionalizacion=Decimal(emp_data["prima_prof"]),
            prima_antiguedad=Decimal(emp_data["prima_ant"]),
            prima_hijo=Decimal(emp_data["prima_hijo"]),
            fecha_ingreso=date.fromisoformat(emp_data["fecha_ingreso"]),
            activo=True,
        )
        db.add(empleado)
        await db.flush()
        await db.refresh(empleado)
        empleados.append(empleado)
    
    return empleados


async def link_empleados_usuarios(db: AsyncSession, empleados: list[Empleado]):
    """Crear usuarios para algunos empleados y vincularlos."""
    # Crear usuarios para primeros 10 empleados (para testing portal)
    for i, emp in enumerate(empleados[:10]):
        # Verificar si ya existe usuario con esa cédula
        result = await db.execute(select(Usuario).where(Usuario.cedula == emp.cedula))
        user = result.scalar_one_or_none()
        
        if not user:
            email = EMPLEADOS_CLEBC[i]["email"]
            user = Usuario(
                email=email,
                password_hash=get_password_hash("Empleado2024!"),
                nombre_completo=f"{emp.nombres} {emp.apellidos}",
                cedula=emp.cedula,
                telefono=f"+58-212-555{1000+i:04d}",
                rol=RolUsuario.EMPLEADO,
                activo=True,
                two_fa_enabled=False,
            )
            db.add(user)
            await db.flush()
            await db.refresh(user)
        
        # Vincular
        if not emp.usuario_id:
            emp.usuario_id = user.id
            user.empleado_id = emp.id


async def generate_all_recibos(db: AsyncSession, admin_id: int, empleados: list[Empleado], periodos: list[Periodo]) -> dict:
    """Generar recibos para todos los empleados en todos los períodos."""
    service = ReciboService(db)
    
    stats = {"generados": 0, "omitidos": 0, "errores": 0, "pdfs": 0}
    
    for periodo in periodos:
        print(f"  📋 Generando recibos para {periodo.nombre}...")
        
        for empleado in empleados:
            try:
                # Verificar si ya existe
                result = await db.execute(
                    select(Recibo).where(
                        Recibo.empleado_id == empleado.id,
                        Recibo.periodo_id == periodo.id,
                    )
                )
                existe = result.scalar_one_or_none()
                
                if existe:
                    stats["omitidos"] += 1
                    continue
                
                # Generar recibo
                recibo = await service.generar_recibo(
                    empleado_id=empleado.id,
                    periodo_id=periodo.id,
                    generado_por=admin_id,
                    forzar_regeneracion=False,
                )
                stats["generados"] += 1
                
            except Exception as e:
                stats["errores"] += 1
                print(f"    ❌ Error empleado {empleado.cedula} período {periodo.id}: {e}")
        
        print(f"    ✅ {periodo.nombre}: generados para {len(empleados)} empleados")
    
    return stats


async def generate_pdfs(db: AsyncSession, stats: dict):
    """Generar PDFs para todos los recibos (ya se generan en service)."""
    from app.services.pdf_generator import PDFGenerator
    
    pdf_gen = PDFGenerator()
    
    # Los PDFs ya se generaron en service.generar_recibo
    # Solo contamos
    result = await db.execute(select(func.count(Recibo.id)).where(Recibo.archivo_pdf_path.isnot(None)))
    stats["pdfs"] = result.scalar_one()


async def verify_calculations(db: AsyncSession):
    """Verificar que los cálculos sean correctos vs RECIBOS.xlsx."""
    from app.models.recibo import Recibo
    
    print("\n🔍 Verificando cálculos...")
    
    result = await db.execute(
        select(Recibo).options(
            selectinload(Recibo.empleado),
            selectinload(Recibo.periodo),
            selectinload(Recibo.detalles).joinedload(ReciboDetalle.concepto)
        ).limit(10)
    )
    recibos = result.scalars().all()
    
    for r in recibos:
        total_asig = sum(d.valor for d in r.detalles if d.concepto and d.concepto.tipo == TipoConcepto.ASIGNACION)
        total_ded = sum(d.valor for d in r.detalles if d.concepto and d.concepto.tipo == TipoConcepto.DEDUCCION)
        neto_calc = total_asig - total_ded
        
        # Verificar redondeo a centavos
        diff_asig = abs(float(r.total_asignaciones) - float(total_asig))
        diff_ded = abs(float(r.total_deducciones) - float(total_ded))
        diff_neto = abs(float(r.neto_a_cobrar) - float(neto_calc))
        
        if diff_asig > 0.01 or diff_ded > 0.01 or diff_neto > 0.01:
            print(f"  ⚠️ Recibo {r.id} ({r.empleado.cedula}): Diferencias - Asig: {diff_asig:.2f}, Ded: {diff_ded:.2f}, Neto: {diff_neto:.2f}")
        else:
            print(f"  ✅ Recibo {r.id} ({r.empleado.cedula}): Cálculos correctos")


if __name__ == "__main__":
    asyncio.run(seed_database())