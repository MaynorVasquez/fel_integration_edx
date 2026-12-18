import os
from xml.sax.saxutils import escape, quoteattr

import frappe
from frappe import _
from frappe.utils import now_datetime, strip_html

from fel_integration_edx.config.fel_datos_certificacion import get_fel_config
from fel_integration_edx.config.fel_series_electronicas import get_fel_serie


def _xml_text(value):
	return escape(str(value or ""))


def _xml_attr(value):
	return quoteattr(str(value or ""))


def generar_xml_dte(sales_invoice_doc):

	fel_conf = get_fel_config()

	doc = frappe.get_doc("Sales Invoice", sales_invoice_doc)
	# 2. Obtener el nombre del perfil POS desde la factura
	pos_profile_name = doc.pos_profile
	if not pos_profile_name:
		frappe.throw(_("La factura {0} no tiene un perfil POS configurado.").format(doc.name))
	# 3. Obtener el POS Profile completo
	pos_profile_doc = frappe.get_doc("POS Profile", pos_profile_name)
	# 4. Leer el campo custom_establecimiento_fel
	establecimiento = pos_profile_doc.custom_establecimiento_fel

	# 2. Obtener el código de cliente
	customer_code = doc.customer
	# 3. Obtener el Customer
	customer_doc = frappe.get_doc("Customer", customer_code)
	# 4. Obtener el campo custom_nit
	nit_cliente = customer_doc.tax_id or "CF"
	# 5 Obtienen el codigo del cliente
	cardcode = customer_doc.get("custom_cardcode") or customer_code

	# obtener serie
	serie_data = get_fel_serie("FCAM - Factura cambiaria", establecimiento)

	# fecha con zona horaria y sin microsegundos
	fecha_emision = now_datetime().strftime("%Y-%m-%dT%H:%M:%S-06:00")

	nombre_cliente = doc.customer_name
	total_factura = f"{float(doc.grand_total):.6f}"
	currency = doc.currency

	# 1. Tomar la dirección completa con HTML
	direccion_raw = doc.address_display or ""
	# 2. Limpiar etiquetas HTML
	direccion_clean = strip_html(direccion_raw).strip()
	# 3. Separar por saltos de línea
	partes = direccion_clean.split("\n")
	# 4. Asignar a variables según el orden
	direccion = partes[0] if len(partes) > 0 else "Ciudad"
	municipio = partes[1] if len(partes) > 1 else "Guatemala"
	departamento = partes[2] if len(partes) > 2 else "Guatemala"
	direccion = direccion or "Ciudad"
	municipio = municipio or "Guatemala"
	departamento = departamento or "Guatemala"

	# items
	items_xml = ""
	linea = 1
	for item in doc.items:
		cantidad = float(item.qty)
		precio_unitario = float(item.price_list_rate)
		total = float(item.amount)
		descuento = float(item.discount_amount)
		descuento_total = "%.6f" % (descuento * cantidad)

		# según estándar:
		precio_linea = "%.6f" % (precio_unitario * cantidad)

		base = total / 1.12
		impuesto = total - base

		monto_gravable = f"{base:.6f}"
		monto_impuesto = f"{impuesto:.6f}"

		items_xml += f"""
        <dte:Item NumeroLinea="{linea}" BienOServicio="B">
            <dte:Cantidad>{cantidad}</dte:Cantidad>
            <dte:UnidadMedida>UNI</dte:UnidadMedida>
			<dte:Descripcion>{_xml_text(item.item_name)}</dte:Descripcion>
            <dte:PrecioUnitario>{precio_unitario}</dte:PrecioUnitario>
            <dte:Precio>{precio_linea}</dte:Precio>
            <dte:Descuento>{descuento_total}</dte:Descuento>
            <dte:Impuestos>
                <dte:Impuesto>
                    <dte:NombreCorto>IVA</dte:NombreCorto>
                    <dte:CodigoUnidadGravable>1</dte:CodigoUnidadGravable>
                    <dte:MontoGravable>{monto_gravable}</dte:MontoGravable>
                    <dte:MontoImpuesto>{monto_impuesto}</dte:MontoImpuesto>
                </dte:Impuesto>
            </dte:Impuestos>
            <dte:Total>{total}</dte:Total>
			<dte:personalizado1>{_xml_text(item.item_code)}</dte:personalizado1>
			<dte:personalizado2>{_xml_text(item.item_name)}</dte:personalizado2>
			<dte:personalizado3>{_xml_text(item.stock_uom)}</dte:personalizado3>
            <dte:personalizado4/>
            <dte:personalizado5/>
            <dte:personalizado6/>
            <dte:personalizado7/>
            <dte:personalizado8/>
            <dte:personalizado9/>
            <dte:personalizado10/>
            <dte:personalizado11/>
            <dte:personalizado12/>
            <dte:personalizado13/>
            <dte:personalizado14/>
            <dte:personalizado15/>
        </dte:Item>
        """
		linea += 1

		# validación para mínimo un ítem
	if not items_xml.strip():
		frappe.throw(_("El documento no tiene ítems válidos para generar FEL."))

	total_impuestos = "%.6f" % (float(total_factura) - float(float(total_factura) / 1.12))

	# complementos (FCAM)
	complementos_xml = f"""
        <dte:Complementos>
            <dte:Complemento  NombreComplemento="GT_Complemento_Cambiaria.xsd" URIComplemento="http://www.sat.gob.gt/dte/fel/CompCambiaria/0.2.0">
                <cfc:AbonosFacturaCambiaria Version="1">
                <cfc:Abono>
                    <cfc:NumeroAbono>1</cfc:NumeroAbono>
                    <cfc:FechaVencimiento>{fecha_emision[:10]}</cfc:FechaVencimiento>
                    <cfc:MontoAbono>{total_factura}</cfc:MontoAbono>
                </cfc:Abono>
                </cfc:AbonosFacturaCambiaria>
            </dte:Complemento>
        </dte:Complementos>
    """

	# armar XML
	xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<dte:GTDocumento
    xmlns:dte="http://www.sat.gob.gt/dte/fel/0.2.0"
    xmlns:cfc="http://www.sat.gob.gt/dte/fel/CompCambiaria/0.2.0"
    xmlns:cno="http://www.sat.gob.gt/face2/ComplementoReferenciaNota/0.2.0"
    xmlns:cex="http://www.sat.gob.gt/face2/ComplementoExportaciones/0.2.0"
    xmlns:cfe="http://www.sat.gob.gt/face2/ComplementoFacturaEspecial/0.2.0"
    xmlns:xs="http://www.w3.org/2001/XMLSchema"
    xmlns:ds="http://www.w3.org/2000/09/xmldsig#"
    Version="0.4">
  <dte:SAT ClaseDocumento="dte">
    <dte:DTE ID="DatosCertificados">
      <dte:DatosEmision ID="DatosEmision">
		<dte:DatosGenerales Tipo={_xml_attr(serie_data["tipo_documento"].split("-")[0].strip())} FechaHoraEmision={_xml_attr(fecha_emision)} CodigoMoneda={_xml_attr(currency)}/>
		<dte:Emisor NITEmisor={_xml_attr(fel_conf["nit_emisor"])} NombreEmisor={_xml_attr(fel_conf["razon_social"])} CodigoEstablecimiento={_xml_attr(serie_data["establecimiento"])} NombreComercial={_xml_attr(fel_conf["nombre_comercial"])} CorreoEmisor={_xml_attr(fel_conf["correo_emisor"])} AfiliacionIVA={_xml_attr(fel_conf["afiliacion_iva"].split("-")[0].strip())}>
          <dte:DireccionEmisor>
			<dte:Direccion>{_xml_text(serie_data["direccion"])}</dte:Direccion>
			<dte:CodigoPostal>{_xml_text(serie_data["codigo_postal"])}</dte:CodigoPostal>
			<dte:Municipio>{_xml_text(serie_data["municipio"].upper())}</dte:Municipio>
			<dte:Departamento>{_xml_text(serie_data["departamento"].upper())}</dte:Departamento>
			<dte:Pais>{_xml_text(fel_conf["pais"])}</dte:Pais>
          </dte:DireccionEmisor>
        </dte:Emisor>
		<dte:Receptor IDReceptor={_xml_attr(nit_cliente)} NombreReceptor={_xml_attr(nombre_cliente)} CorreoReceptor={_xml_attr(doc.contact_email or "no-definido@correo.com")}>
          <dte:DireccionReceptor>
			<dte:Direccion>{_xml_text(direccion)}</dte:Direccion>
            <dte:CodigoPostal>01010</dte:CodigoPostal>
			<dte:Municipio>{_xml_text(municipio)}</dte:Municipio>
			<dte:Departamento>{_xml_text(departamento)}</dte:Departamento>
            <dte:Pais>GT</dte:Pais>
          </dte:DireccionReceptor>
        </dte:Receptor>
        <dte:Frases>
          <dte:Frase TipoFrase="1" CodigoEscenario="1"/>
          <dte:Frase TipoFrase="2" CodigoEscenario="1"/>
        </dte:Frases>
        <dte:Items>
            {items_xml}
        </dte:Items>
        <dte:Totales>
          <dte:TotalImpuestos>
            <dte:TotalImpuesto NombreCorto="IVA" TotalMontoImpuesto="{total_impuestos}"/>
          </dte:TotalImpuestos>
          <dte:GranTotal>{total_factura}</dte:GranTotal>
        </dte:Totales>
          {complementos_xml}
      </dte:DatosEmision>
    </dte:DTE>
    <dte:Personalizado>
	  <dte:Personalizado1>{_xml_text(doc.name)}</dte:Personalizado1>
      <dte:Personalizado10/>
      <dte:Personalizado11/>
      <dte:Personalizado12/>
      <dte:Personalizado13/>
      <dte:Personalizado14/>
      <dte:Personalizado15/>
      <dte:Personalizado16/>
      <dte:Personalizado17/>
      <dte:Personalizado18/>
      <dte:Personalizado19/>
      <dte:Personalizado2>306</dte:Personalizado2>
      <dte:Personalizado20/>
      <dte:Personalizado21/>
      <dte:Personalizado3>Tienda</dte:Personalizado3>
      <dte:Personalizado4>2 FEL</dte:Personalizado4>
	  <dte:Personalizado5>{_xml_text(cardcode)}</dte:Personalizado5>
	  <dte:Personalizado6>{_xml_text(nombre_cliente)}</dte:Personalizado6>
      <dte:Personalizado7/>
      <dte:Personalizado9>Tienda</dte:Personalizado9>
    </dte:Personalizado>
  </dte:SAT>
</dte:GTDocumento>
"""
	return xml
