# MakeBill — Sistema de Facturación para Impresión 3D

Aplicación de escritorio local para empresas de impresión 3D. Gestiona inventario, equipos, cotizaciones, facturas y contabilidad anual según normativa DIAN (Colombia).

## Requisitos

- Python 3.10 o superior
- Windows 10/11

## Instalación

```bash
pip install -r requirements.txt
```

## Ejecución

```bash
python main.py
```

## Módulos

| Módulo | Descripción |
|--------|-------------|
| Dashboard | Resumen general: cotizaciones recientes, estadísticas y resumen contable del año |
| Inventario | Materiales e insumos con alertas de stock mínimo |
| Equipos | Impresoras 3D con estado y tarifa por hora |
| Cotizador | Crear cotizaciones con ítems, IVA y PDF. Conversión directa a factura |
| Facturación | Gestión de facturas: marcar pagada, anular y PDF con datos DIAN |
| Contabilidad | Registro anual de ingresos/egresos, resumen mensual y saldo IVA |
| Configuración | Datos de empresa, resolución DIAN, prefijos y textos de documentos |

## Flujo principal

1. Configura los datos en **Configuración**
2. Agrega clientes desde **Cotizador → Clientes**
3. Crea una cotización y genera el PDF
4. Cuando el cliente aprueba → **→ Facturar** convierte la cotización en factura
5. Al recibir el pago → **Marcar Pagada** (registra en contabilidad automáticamente)

## Almacenamiento

Todos los datos se guardan en `data/` como archivos JSON.
Los PDFs generados quedan en `exports/quotes/` y `exports/invoices/`.
