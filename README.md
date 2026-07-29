# 🚦 Sistema de Diagnóstico y Optimización de Ciclos Semafóricos

[![Estado: Desarrollo (Avance 30%)](https://img.shields.io/badge/Estado-Desarrollo%20(30%25)-blue.svg)](#)
[![Universidad de Montevideo - FI](https://img.shields.io/badge/UM-Facultad%20de%20Ingenier%C3%ADa-darkred.svg)](#)
[![Sponsor: CIEMSA](https://img.shields.io/badge/Sponsor-CIEMSA-005599.svg)](#)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-yellow.svg)](#)
[![SUMO & TraCI](https://img.shields.io/badge/Simulaci%C3%B3n-SUMO%20%7C%20TraCI-green.svg)](#)

> **Proyecto Final de Carrera — Facultad de Ingeniería, Universidad de Montevideo**  
> *Desarrollo de un sistema de diagnóstico mediante visión computacional y algoritmos de optimización para el tránsito urbano.*

---

## 📋 Descripción del Proyecto
Este repositorio contiene el código fuente, modelos matemáticos, pipelines de visión artificial y entorno de simulación para un **sistema integral de diagnóstico y control semafórico adaptativo en corredores urbanos**. 

El objetivo es contrastar cuantitativa y visualmente el flujo de tránsito y la coordinación semafórica actual frente a un plan óptimo dinámico. Para ello, el sistema procesa video de cámaras de tráfico en tiempo real, estima flujos y saturación de colas, calcula ciclos y repartos óptimos mediante modelos de ingeniería vial, y valida el comportamiento en un entorno de simulación de ciclo cerrado.

### ✨ Diferenciales del Sistema
- **Sin aforos manuales:** Extracción continua de microdatos viales a partir de video crudo utilizando Visión Computacional.
- **Modelos Matemáticos & IA:** Integración de la fórmula de **Webster** (cálculo de ciclo/splits), **MAXBAND/MULTIBAND** (coordinación de *offsets* bidireccionales) y lógica difusa (**Mamdani**) para el control ciclo a ciclo.
- **Validación Segura:** Simulación end-to-end conectando Python con el simulador **SUMO** vía **TraCI**, tomando como piloto intersecciones en la Ruta Interbalnearia.
- **Dashboard de Diagnóstico:** Plataforma web para ingenieros de tránsito que compara planes vigentes vs. planes óptimos.

---

## 🏗️ Arquitectura y Módulos del Repositorio

El proyecto se divide en 6 componentes principales dentro del directorio raíz:

```text
pfc-optimizacion-semaforos/
│
├── docs/                 # Documentación formal, avances PFC y diagramas de arquitectura
├── cv_module/            # Módulo de Computer Vision (detección, conteo por carril, colas)
├── sumo_simulation/      # Escenarios viales de SUMO (.net.xml) y cliente TraCI end-to-end
├── core_logic/           # Algoritmos de optimización (Webster, MAXBAND, lógica difusa)
├── dashboard_web/        # Interfaz web de visualización para diagnóstico arterial
└── database/             # Esquemas relacionales y scripts de persistencia de métricas
