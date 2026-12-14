<?xml version='1.0' encoding='utf-8'?>
<qgis version="3.44.0" styleCategories="Symbology|Labeling|Rendering">
  <renderer-v2 type="categorizedSymbol" attr="automated_status">
    <categories>
      <category value="eligible" label="eligible" symbol="0" render="true" type="string" />
      <category value="needs_review" label="needs_review" symbol="1" render="true" type="string" />
      <category value="rejected" label="rejected" symbol="2" render="true" type="string" />
    </categories>
    <symbols>
      <symbol type="line" name="0" alpha="1">
        <layer class="SimpleLine" enabled="1">
          <Option type="Map">
            <Option name="line_color" type="QString" value="#179654" />
            <Option name="line_width" type="QString" value="0.8" />
            <Option name="line_style" type="QString" value="dash" />
          </Option>
        </layer>
      </symbol>
      <symbol type="line" name="1" alpha="1">
        <layer class="SimpleLine" enabled="1">
          <Option type="Map">
            <Option name="line_color" type="QString" value="#fa9300" />
            <Option name="line_width" type="QString" value="0.8" />
            <Option name="line_style" type="QString" value="dash" />
          </Option>
        </layer>
      </symbol>
      <symbol type="line" name="2" alpha="1">
        <layer class="SimpleLine" enabled="1">
          <Option type="Map">
            <Option name="line_color" type="QString" value="#e12a36" />
            <Option name="line_width" type="QString" value="0.8" />
            <Option name="line_style" type="QString" value="dash" />
          </Option>
        </layer>
      </symbol>
    </symbols>
  </renderer-v2>
</qgis>