"""Package the declarative Frog extension as an installable VSIX (stdlib only)."""

import json
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET
import zipfile


def package():
    source = Path(__file__).resolve().parent / 'vscode'
    shutil.copy2(source.parent.parent / 'LICENSE', source / 'LICENSE')
    metadata = json.loads((source / 'package.json').read_text())
    output = source.parent.parent / 'releases' / f"{metadata['name']}-{metadata['version']}.vsix"
    output.parent.mkdir(exist_ok=True)
    ns = 'http://schemas.microsoft.com/developer/vsx-schema/2011'
    ET.register_namespace('', ns)
    root = ET.Element(f'{{{ns}}}PackageManifest', Version='2.0.0')
    header = ET.SubElement(root, 'Metadata')
    ET.SubElement(header, 'Identity', Language='en-US', Id=metadata['name'],
                  Version=metadata['version'], Publisher=metadata['publisher'])
    ET.SubElement(header, 'DisplayName').text = metadata['displayName']
    ET.SubElement(header, 'Description').text = metadata['description']
    ET.SubElement(header, 'Categories').text = ','.join(metadata['categories'])
    properties = ET.SubElement(header, 'Properties')
    ET.SubElement(properties, 'Property', Id='Microsoft.VisualStudio.Code.Engine',
                  Value=metadata['engines']['vscode'])
    ET.SubElement(properties, 'Property', Id='Microsoft.VisualStudio.Code.ExtensionDependencies', Value='')
    ET.SubElement(properties, 'Property', Id='Microsoft.VisualStudio.Code.ExtensionPack', Value='')
    installation = ET.SubElement(root, 'Installation')
    ET.SubElement(installation, 'InstallationTarget', Id='Microsoft.VisualStudio.Code')
    ET.SubElement(root, 'Dependencies')
    assets = ET.SubElement(root, 'Assets')
    ET.SubElement(assets, 'Asset', Type='Microsoft.VisualStudio.Code.Manifest',
                  Path='extension/package.json', Addressable='true')
    ET.SubElement(assets, 'Asset', Type='Microsoft.VisualStudio.Services.Content.Details',
                  Path='extension/README.md', Addressable='true')
    if metadata.get('icon'):
        ET.SubElement(header, 'Icon').text = 'extension/' + metadata['icon']
        ET.SubElement(assets, 'Asset', Type='Microsoft.VisualStudio.Services.Icons.Default',
                      Path='extension/' + metadata['icon'], Addressable='true')
    types = ET.Element('Types', xmlns='http://schemas.openxmlformats.org/package/2006/content-types')
    for extension, content_type in [('json', 'application/json'), ('md', 'text/markdown'),
                                    ('vsixmanifest', 'text/xml'), ('png', 'image/png')]:
        ET.SubElement(types, 'Default', Extension=extension, ContentType=content_type)
    with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('extension.vsixmanifest', ET.tostring(root, encoding='utf-8', xml_declaration=True))
        archive.writestr('[Content_Types].xml', ET.tostring(types, encoding='utf-8', xml_declaration=True))
        for path in sorted(source.rglob('*')):
            if path.is_file():
                if path.suffix == '.json':
                    json.loads(path.read_text())
                archive.write(path, 'extension/' + path.relative_to(source).as_posix())
    print(output)


if __name__ == '__main__':
    package()
