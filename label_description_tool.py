"""Label Description Tool 

Fuer jede Kategorie eines kategorisierten Layers (Einzelwerte):
  1. Label = Wert des Label-Felds (Zuordnung ueber das Symbol-Feld)
  2. optional: Kategorien nach Sortierfeld ordnen (auf-/absteigend)
"""
from qgis.PyQt.QtCore import QVariant
from qgis.core import (QgsProcessingAlgorithm, QgsProcessingException, QgsFeatureRequest,
                       QgsProcessingParameterVectorLayer, QgsProcessingParameterField,
                       QgsProcessingParameterEnum, QgsCategorizedSymbolRenderer)


def nv(v):
    """QGIS-NULL -> None"""
    return None if v is None or (isinstance(v, QVariant) and v.isNull()) else v


def key(v):
    """Vergleichsschluessel als Text; NULL / leer -> 'None'"""
    v = nv(v)
    return 'None' if v in (None, '') else str(v)


class LabelDescriptionTool(QgsProcessingAlgorithm):

    def name(self): return 'label_description_tool'
    def displayName(self): return 'Label Description Tool'
    def createInstance(self): return LabelDescriptionTool()
    def flags(self): return super().flags() | QgsProcessingAlgorithm.FlagNoThreading  # Stil im Hauptthread aendern

    def shortHelpString(self):
        return ('Setzt fuer jede Kategorie (Einzelwerte) das Label aus dem Label-Feld. '
                'Optional werden die Kategorien nach dem Sortierfeld geordnet.')

    def initAlgorithm(self, config=None):
        fld = lambda n, d, opt=True: QgsProcessingParameterField(n, d, parentLayerParameterName='LAYER', optional=opt)
        for p in (QgsProcessingParameterVectorLayer('LAYER', 'Feature-Layer'),
                  fld('SYMBOL', 'Symbol-Feld (leer = Feld der Symbolisierung)'),
                  fld('LABEL', 'Label-Text', False),
                  fld('SORT', 'Sortierfeld'),
                  QgsProcessingParameterEnum('ORDER', 'Sortierreihenfolge', ['aufsteigend', 'absteigend'], defaultValue=0)):
            self.addParameter(p)

    def processAlgorithm(self, parameters, context, feedback):
        s = lambda n: self.parameterAsString(parameters, n, context)
        layer = self.parameterAsVectorLayer(parameters, 'LAYER', context)

        # --- Validierung ---
        r = layer.renderer()
        if not isinstance(r, QgsCategorizedSymbolRenderer):
            raise QgsProcessingException(f'Als Symbolisierungs Typ wurde "{type(r).__name__}" erkannt. Bitte aendern Sie '
                                         'Ihren Symbolisierungs Typ zu "Kategorisiert" bzw. "Einzelwerte".')
        r, fields = r.clone(), layer.fields()
        rfield = r.classAttribute()
        if rfield not in fields.names():
            raise QgsProcessingException('Die Kategorisierung muss auf einem Feld basieren, nicht auf einem Ausdruck.')
        sym, lab, srt = s('SYMBOL') or rfield, s('LABEL'), s('SORT')
        for n in filter(None, (sym, lab, srt)):
            f = fields.field(n)
            if not (f.isNumeric() or f.type() == QVariant.String):
                raise QgsProcessingException(f'Der Feldtyp "{f.typeName()}" des angegebenen Feldes "{n}" ist nicht korrekt. '
                                             'Moeglich sind Text, Ganzzahl und Dezimalzahl.')

        # --- Daten einmal lesen: je Symbolwert der erste Datensatz ---
        req = QgsFeatureRequest().setFlags(QgsFeatureRequest.NoGeometry)
        req.setSubsetOfAttributes(list({sym, rfield, lab} | ({srt} if srt else set())), fields)
        data, rvals = {}, set()
        for f in layer.getFeatures(req):
            rvals.add(key(f[rfield]))
            data.setdefault(key(f[sym]), f)
        vtbp = rvals & set(data)  # zu bearbeitende Werte = Schnittmenge Symbolisierungs-Feld / Symbol-Feld
        if rvals - vtbp:
            feedback.pushWarning(f'Die folgenden Werte "{sorted(rvals - vtbp)}" sind nicht in der Schnittmenge '
                                 'enthalten und werden nicht verarbeitet!')

        # --- Label ---
        cats = r.categories()
        for c in cats:
            k = key(c.value())
            if k in vtbp:
                v = nv(data[k][lab])
                c.setLabel('' if v is None else str(v))
        feedback.pushInfo('Die Beschriftung wurde aktualisiert')

        # --- Sortierung (NULL / "alle anderen Werte" bleibt unten) ---
        if srt:
            sv = {k: nv(data[k][srt]) for k in vtbp}
            other = [c for c in cats if key(c.value()) == 'None']
            rest = [c for c in cats if key(c.value()) != 'None']
            if all(key(c.value()) in sv for c in rest):
                rest.sort(key=lambda c: (sv[key(c.value())] is not None, sv[key(c.value())]),
                          reverse=self.parameterAsEnum(parameters, 'ORDER', context) == 1)
                cats = rest + other
                feedback.pushInfo('Die Sortierung wurde durchgefuehrt')
            else:
                feedback.pushWarning('Es konnte keine uebereinstimmende Schnittmenge aus Kategorien und den angegebenen '
                                     'Werten aus dem Symbolisierungs-Feld gefunden werden. Die Sortierung wird nicht ausgefuehrt.')

        r.deleteAllCategories()
        for c in cats:
            r.addCategory(c)
        layer.setRenderer(r)
        layer.triggerRepaint()
        feedback.pushInfo(f'{len(cats)} Kategorien verarbeitet.')
        return {}