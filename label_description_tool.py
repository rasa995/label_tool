"""Label Description Tool – QGIS-Port des ArcGIS-Pro-Werkzeugs (LfU).

Fuer jede Kategorie eines kategorisierten Layers (Einzelwerte):
  1. Label        = Wert des Label-Felds (Zuordnung ueber das Symbol-Feld)
  2. Beschreibung = Text mit [Feld]-Platzhaltern (; = Zeilenumbruch), als neue Zeile unter dem Label
                    (QGIS-Kategorien haben kein eigenes Beschreibungs-Attribut wie ArcGIS)
  3. optional: Kategorien nach Sortierfeld ordnen (auf-/absteigend)
"""
import re
from qgis.PyQt.QtCore import QVariant
from qgis.core import (QgsProcessingAlgorithm, QgsProcessingException, QgsFeatureRequest,
                       QgsProcessingParameterVectorLayer, QgsProcessingParameterField,
                       QgsProcessingParameterString, QgsProcessingParameterBoolean,
                       QgsProcessingParameterEnum, QgsCategorizedSymbolRenderer)

PH = re.compile(r'\[([^\]]*)\]')  # [Feldname]


def nv(v):
    """QGIS-NULL -> None"""
    return None if v is None or (isinstance(v, QVariant) and v.isNull()) else v


def key(v):
    """Vergleichsschluessel wie str() im Original; NULL / leer -> 'None'"""
    v = nv(v)
    return 'None' if v in (None, '') else str(v)


def txt(v):
    v = nv(v)
    return '' if v is None else str(v)


class LabelDescriptionTool(QgsProcessingAlgorithm):

    def name(self): return 'label_description_tool'
    def displayName(self): return 'Label Description Tool'
    def createInstance(self): return LabelDescriptionTool()
    def flags(self): return super().flags() | QgsProcessingAlgorithm.FlagNoThreading  # Stil im Hauptthread aendern

    def shortHelpString(self):
        return ('Setzt fuer jede Kategorie (Einzelwerte) das Label aus dem Label-Feld und haengt die '
                'Beschreibung als neue Zeile an. Beschreibungs-Text (eine Zeile je Eintrag): [Feld] = Platzhalter, '
                '[] wird durch das gewaehlte Beschreibungs-Feld ersetzt, ; = Zeilenumbruch. '
                'Optional werden die Kategorien nach dem Sortierfeld geordnet.')

    def initAlgorithm(self, config=None):
        fld = lambda n, d, opt=True: QgsProcessingParameterField(n, d, parentLayerParameterName='LAYER', optional=opt)
        for p in (QgsProcessingParameterVectorLayer('LAYER', 'Feature-Layer'),
                  fld('SYMBOL', 'Symbol-Feld (leer = Feld der Symbolisierung)'),
                  fld('LABEL', 'Label-Text', False),
                  fld('DESC_FIELD', 'Beschreibungs Feld (ersetzt [] im Text)'),
                  QgsProcessingParameterString('DESC_TEXT', 'Beschreibungs-Text', multiLine=True, optional=True),
                  QgsProcessingParameterBoolean('EXCEL', 'Excel Zeilenumbruch (Umbrueche entfernen)', False),
                  QgsProcessingParameterString('BREAK', 'Individueller Zeilenumbruch nach Zeichenkette', optional=True),
                  fld('SORT', 'Sortierfeld'),
                  QgsProcessingParameterEnum('ORDER', 'Sortierreihenfolge', ['aufsteigend', 'absteigend'], defaultValue=0)):
            self.addParameter(p)

    def processAlgorithm(self, parameters, context, feedback):
        s = lambda n: self.parameterAsString(parameters, n, context)
        layer = self.parameterAsVectorLayer(parameters, 'LAYER', context)

        # --- Validierung (ParameterValidator) ---
        r = layer.renderer()
        if not isinstance(r, QgsCategorizedSymbolRenderer):
            raise QgsProcessingException(f'Als Symbolisierungs Typ wurde "{type(r).__name__}" erkannt. Bitte aendern Sie '
                                         'Ihren Symbolisierungs Typ zu "Kategorisiert" bzw. "Einzelwerte".')
        r, fields = r.clone(), layer.fields()
        names, rfield = fields.names(), r.classAttribute()
        if rfield not in names:
            raise QgsProcessingException('Die Kategorisierung muss auf einem Feld basieren, nicht auf einem Ausdruck.')
        sym, lab, srt, brk = s('SYMBOL') or rfield, s('LABEL'), s('SORT'), s('BREAK')
        for n in filter(None, (sym, lab, s('DESC_FIELD'), srt)):
            f = fields.field(n)
            if not (f.isNumeric() or f.type() == QVariant.String):
                raise QgsProcessingException(f'Der Feldtyp "{f.typeName()}" des angegebenen Feldes "{n}" ist nicht korrekt. '
                                             'Moeglich sind Text, Ganzzahl und Dezimalzahl.')
        # Jede Zeile = ein Wert der Multi-Value-Liste, mit ; verbunden; [] wird durch [Beschreibungs-Feld] ersetzt
        text = ';'.join(s('DESC_TEXT').splitlines())
        text = text.replace('[]', f'[{s("DESC_FIELD")}]' if s('DESC_FIELD') else '')
        if text.count('[') != text.count(']'):
            feedback.pushWarning('Die Anzahl der vorkommenden eckigen Klammern ist ungerade! '
                                 'Moegliche angegebene Felder werden nicht erkannt.')
        ph = PH.findall(text)
        missing = sorted(set(ph) - set(names))
        if missing:
            raise QgsProcessingException(f'Das Feld / die Felder {missing} wurden nicht im angegebenen Feature-Layer '
                                         'gefunden. Bitte ueberpruefen Sie die Felder in der Beschreibung.')

        # --- Daten einmal lesen: je Symbolwert der erste Datensatz ---
        req = QgsFeatureRequest().setFlags(QgsFeatureRequest.NoGeometry)
        req.setSubsetOfAttributes(list({sym, rfield, lab, *ph} | ({srt} if srt else set())), fields)
        data, rvals = {}, set()
        for f in layer.getFeatures(req):
            rvals.add(key(f[rfield]))
            data.setdefault(key(f[sym]), f)
        vtbp = rvals & set(data)  # zu bearbeitende Werte = Schnittmenge Symbolisierungs-Feld / Symbol-Feld
        if rvals - vtbp:
            feedback.pushWarning(f'Die folgenden Werte "{sorted(rvals - vtbp)}" sind nicht in der Schnittmenge '
                                 'enthalten und werden nicht verarbeitet!')

        excel = self.parameterAsBool(parameters, 'EXCEL', context)

        def describe(f):
            d = text
            if ph:  # Platzhalter ersetzen, Klammern entfernen, ; -> Zeilenumbruch
                d = PH.sub(lambda m: txt(f[m.group(1)]), d).replace('[', '').replace(']', '').replace(';', '\n')
            if brk:
                d = d.replace(brk, brk + '\n')
            if excel:
                d = d.replace('\n', ' ').replace('\r', ' ')
            return d

        # --- Label + Beschreibung ---
        cats = r.categories()
        for c in cats:
            k = key(c.value())
            if k in vtbp:                  # Label aus Label-Feld, Beschreibung mit Feldwerten
                base, d = txt(data[k][lab]), describe(data[k])
            elif text and not ph:          # fester Text ohne Platzhalter gilt fuer alle Kategorien (wie Original)
                base, d = c.label(), describe(None)
                if base.endswith('\n' + d):
                    continue               # nicht doppelt anhaengen bei erneutem Lauf
            else:
                continue
            c.setLabel(base + ('\n' + d if d else ''))
        feedback.pushInfo('Die Beschriftung und Beschreibung wurden aktualisiert')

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
