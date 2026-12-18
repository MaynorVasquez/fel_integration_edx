from datetime import datetime
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from lxml import etree

from fel_integration_edx.fel_factura.b_generar_xml import generar_xml_dte


class AttrDict(dict):
	__getattr__ = dict.get


class TestGenerarXML(TestCase):
	def test_escapa_texto_y_atributos_dinamicos(self):
		invoice = SimpleNamespace(
			name="ACC-SINV-&-0001",
			pos_profile="POS Principal",
			customer="CUST-001",
			customer_name='Cliente & "Especial"',
			grand_total=112,
			currency="GTQ",
			address_display="5a Avenida &amp; Calle\nGuatemala\nGuatemala",
			contact_email="cliente+fel@example.com",
			items=[
				SimpleNamespace(
					qty=1,
					price_list_rate=112,
					amount=112,
					discount_amount=0,
					item_name="Producto & Más",
					item_code="ITEM<A>",
					stock_uom="Unidad",
				)
			],
		)
		pos_profile = SimpleNamespace(custom_establecimiento_fel=1)
		customer = AttrDict(tax_id="CF", custom_cardcode="C&A")

		def get_doc(doctype, _name):
			return {
				"Sales Invoice": invoice,
				"POS Profile": pos_profile,
				"Customer": customer,
			}[doctype]

		fel_config = {
			"nit_emisor": "1234",
			"razon_social": "Empresa & Compañía",
			"nombre_comercial": 'Tienda "Central"',
			"correo_emisor": "fel@example.com",
			"afiliacion_iva": "GEN - General",
			"pais": "GT",
		}
		serie = {
			"tipo_documento": "FCAM - Factura cambiaria",
			"establecimiento": 1,
			"direccion": "Zona 1 & Centro",
			"codigo_postal": "01001",
			"municipio": "Guatemala",
			"departamento": "Guatemala",
		}

		with (
			patch(
				"fel_integration_edx.fel_factura.b_generar_xml.frappe.get_doc",
				side_effect=get_doc,
			),
			patch(
				"fel_integration_edx.fel_factura.b_generar_xml.get_fel_config",
				return_value=fel_config,
			),
			patch(
				"fel_integration_edx.fel_factura.b_generar_xml.get_fel_serie",
				return_value=serie,
			),
			patch(
				"fel_integration_edx.fel_factura.b_generar_xml.now_datetime",
				return_value=datetime(2026, 12, 18, 10, 0, 0),
			),
		):
			xml = generar_xml_dte(invoice.name)

		root = etree.fromstring(xml.encode())
		ns = {"dte": "http://www.sat.gob.gt/dte/fel/0.2.0"}
		receptor = root.find(".//dte:Receptor", namespaces=ns)
		descripcion = root.findtext(".//dte:Descripcion", namespaces=ns)
		item_code = root.findtext(".//dte:personalizado1", namespaces=ns)

		self.assertEqual(receptor.get("NombreReceptor"), 'Cliente & "Especial"')
		self.assertEqual(descripcion, "Producto & Más")
		self.assertEqual(item_code, "ITEM<A>")
