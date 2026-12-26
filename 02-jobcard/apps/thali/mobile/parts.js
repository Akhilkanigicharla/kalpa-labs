// Kalpa Thali store app: small shared parts (button, segmented choice, field, card, bar, fact row).
import { Pressable, Text, TextInput, View } from 'react-native';

export function Btn({ s, label, onPress, kind = 'plain', testID, disabled }) {
  const box = kind === 'primary' ? s.btnPrimary : kind === 'link' ? s.btnLink : kind === 'danger' ? s.btnDanger : s.btn;
  const txt = kind === 'primary' ? s.btnPrimaryText : kind === 'danger' ? s.btnDangerText : s.btnText;
  return (
    <Pressable testID={testID} accessibilityRole="button" accessibilityLabel={label} disabled={disabled} onPress={onPress}
      style={({ pressed }) => [box, pressed && { opacity: 0.75, transform: [{ scale: 0.98 }] }, disabled && { opacity: 0.5 }]}>
      <Text style={txt}>{label}</Text>
    </Pressable>
  );
}

export function Seg({ s, value, options, onChange, label }) {
  return (
    <View style={s.seg} accessibilityRole="radiogroup" accessibilityLabel={label}>
      {options.map(([k, text]) => (
        <Pressable key={k} testID={`seg-${k}`} accessibilityRole="radio" accessibilityState={{ checked: value === k }}
          onPress={() => onChange(k)} style={[s.segO, value === k && s.segOn]}>
          <Text style={[s.segText, value === k && s.segTextOn]}>{text}</Text>
        </Pressable>
      ))}
    </View>
  );
}

export function Field({ s, label, error, ...rest }) {
  return (
    <View style={s.field}>
      <Text style={s.label}>{label}</Text>
      <TextInput style={[s.input, error && s.inputErr]} accessibilityLabel={label} placeholderTextColor={s.muted.color} {...rest} />
      {error ? <Text style={s.err}>{error}</Text> : null}
    </View>
  );
}

export function Card({ s, children, style }) { return <View style={[s.card, style]}>{children}</View>; }

export function Bar({ s, c, value, max, color }) {
  const pct = max > 0 ? Math.min(1, value / max) : 0;
  return <View style={s.barTrack}><View style={[s.barFill, { width: `${Math.round(pct * 100)}%`, backgroundColor: value > max ? c.flame : color || c.world }]} /></View>;
}

export function Row({ s, k, v }) { return <View style={s.row}><Text style={s.body}>{k}</Text><Text style={s.num}>{v}</Text></View>; }
