
import xml.etree.ElementTree as ET
from pathlib import Path

ruta = Path("xml/opcua_di_1.05.0_2025_11_15.xml")

tree = ET.parse(ruta)
root = tree.getroot()

ns = {
    "ua": "http://opcfoundation.org/UA/2011/03/UANodeSet.xsd"
}

for elemento in root:
    node_id = elemento.attrib.get("NodeId", "")

    if node_id.endswith("=190"):
        print("\n=== NODO 190 ENCONTRADO ===")
        print(ET.tostring(elemento, encoding="unicode"))
        break
else:
    print("No se encontró el NodeId 190.")
    print("NamespaceUris:")

    for uri in root.findall("ua:NamespaceUris/ua:Uri", ns):
        print(uri.text)
