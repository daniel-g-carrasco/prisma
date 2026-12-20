# SPDX-License-Identifier: GPL-3.0-or-later
"""Synthetic model shared by the source suite and installed package checks."""

GUID = "0PrismaSynthetic000001"
SECOND_GUID = "0PrismaSynthetic000011"
MISSING_POLYGON = "#20=IFCPOLYLOOP((#21,#22,#23,#24));\n"
IFC = f"""ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('ViewDefinition [DesignTransferView]'),'2;1');
FILE_NAME('sample.ifc','2026-01-01T00:00:00',(''),(''),'','','');
FILE_SCHEMA(('IFC4'));
ENDSEC;
DATA;
#1=IFCCARTESIANPOINT((0.,0.,0.));
#2=IFCAXIS2PLACEMENT3D(#1,$,$);
#3=IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.E-5,#2,$);
#4=IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.);
#5=IFCUNITASSIGNMENT((#4));
#6=IFCPROJECT('0PrismaSynthetic000002',$,'Synthetic',$,$,$,$,(#3),#5);
#10=IFCRECTANGLEPROFILEDEF(.AREA.,$,$,4.,4.);
#11=IFCDIRECTION((0.,0.,1.));
#12=IFCEXTRUDEDAREASOLID(#10,#2,#11,2.);
#13=IFCSHAPEREPRESENTATION(#3,'Body','SweptSolid',(#12));
#14=IFCPRODUCTDEFINITIONSHAPE($,$,(#13));
#15=IFCLOCALPLACEMENT($,#2);
#16=IFCBUILDINGELEMENTPROXY('{GUID}',$,'Inspection block','Synthetic object',$,#15,#14,'DEMO',.NOTDEFINED.);
#17=IFCPROPERTYSINGLEVALUE('Finish',$,IFCLABEL('Matte'),$);
#18=IFCPROPERTYSET('0PrismaSynthetic000003',$,'Sample', $,(#17));
#19=IFCRELDEFINESBYPROPERTIES('0PrismaSynthetic000004',$,$,$,(#16),#18);
ENDSEC;
END-ISO-10303-21;
"""


if __name__ == "__main__":
    import sys
    from pathlib import Path

    with Path(sys.argv[1]).open("x", encoding="utf-8") as stream:
        stream.write(IFC)
