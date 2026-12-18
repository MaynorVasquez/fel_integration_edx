from zeep import Client
from zeep.transports import Transport

from fel_integration_edx.config.fel_datos_certificacion import get_fel_config


def enviar_xml_dte(xml, tipo_documento="FCAM"):
	fel_conf = get_fel_config()
	wsdl = fel_conf["url"]
	document_content = xml.strip()
	try:
		transport = Transport(timeout=15, operation_timeout=90)
		client = Client(wsdl=wsdl, transport=transport)
		response = client.service.CreateDocumentWithCustomResponse(
			Area=fel_conf["area"],
			Password=fel_conf["contraseña"],
			DocumentType=tipo_documento,
			DocumentContent=document_content,
			Connector="Xslt",
			ConvertDocument=True,
			SignDocument=True,
			PrintDocument=True,
		)
		return str(response)

	except Exception as e:
		raise RuntimeError(f"Error al conectarse al certificador: {e}") from e
