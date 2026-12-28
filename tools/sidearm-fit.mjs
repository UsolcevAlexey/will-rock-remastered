// Bind-space fit in the original null97 axes. Taper only the grip,
// keeping the trigger guard and the slide on the upper scale.
export function fit([x,y,z]) {
  const ramp = value => Math.max(0, Math.min(1, value));
  const t = ramp((.24-y)/.36) * ramp((x+.12)/.34);
  const mix = (a,b) => a + t*(b-a);
  return [
    mix(1.76,1.94) + z*mix(13.1,9),
    mix(6.12 + y*11.3, 5.96 + y*13.2),
    mix(11.38 - x*14.3, 5.7 - x*10.2)
  ];
}
