import html
from unittest import TestCase

from fel_integration_edx.fel_factura.e_procesar_dte import procesar_dte


class TestProcesarDTE(TestCase):
	def test_procesa_respuesta_certificada(self):
		dte = """<?xml version="1.0" encoding="UTF-8"?>
<dte:GTDocumento xmlns:dte="http://www.sat.gob.gt/dte/fel/0.2.0">
  <dte:SAT>
    <dte:DTE>
      <dte:DatosEmision>
        <dte:Emisor CodigoEstablecimiento="2">
          <dte:DireccionEmisor><dte:Direccion>Zona 1</dte:Direccion></dte:DireccionEmisor>
        </dte:Emisor>
      </dte:DatosEmision>
      <dte:Certificacion>
        <dte:NumeroAutorizacion Serie="ABC" Numero="123">uuid-prueba</dte:NumeroAutorizacion>
        <dte:FechaHoraCertificacion>2026-12-18T10:00:00-06:00</dte:FechaHoraCertificacion>
      </dte:Certificacion>
    </dte:DTE>
  </dte:SAT>
</dte:GTDocumento>"""
		response = (
			"<ProcessResult><HasError>false</HasError><TextData><![CDATA[<DTE>"
			f"{html.escape(dte)}"
			"</DTE>]]></TextData></ProcessResult>"
		)

		result = procesar_dte(response)

		self.assertEqual(result["status"], "success")
		self.assertEqual(result["uuid"], "uuid-prueba")
		self.assertEqual(result["serie"], "ABC")
		self.assertEqual(result["numero"], "123")
		self.assertEqual(result["codigo_establecimiento"], "2")
		self.assertEqual(result["direccion_emisor"], "Zona 1")

	def test_devuelve_error_del_certificador(self):
		response = """<ProcessResult>
            <HasError>true</HasError>
            <Error><Code>EDX-01</Code><Description>Documento rechazado</Description></Error>
        </ProcessResult>"""

		result = procesar_dte(response)

		self.assertEqual(result["status"], "error")
		self.assertEqual(result["codigo_error"], "EDX-01")
		self.assertEqual(result["error"], "Documento rechazado")

	def test_rechaza_respuesta_sin_dte(self):
		response = "<ProcessResult><HasError>false</HasError><TextData>vacío</TextData></ProcessResult>"

		result = procesar_dte(response)

		self.assertEqual(result["status"], "error")
		self.assertIn("no contiene un DTE", result["error"])
