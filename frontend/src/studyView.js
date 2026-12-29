/* Keep the study boundary fitted while the map is in its overview. */
export function studyView(map, bounds, container) {
  let overview = false;
  const padding = () => {
    const inset = Math.min(24, Math.max(12, Math.round(container.clientWidth * 0.035)));
    return [inset, inset];
  };
  function reset() {
    map.fitBounds(bounds, { padding: padding(), animate: false });
    overview = true;
  }
  const leaveOverview = () => { overview = false; };
  map.on("dragstart zoomstart", leaveOverview);
  reset();
  const observer = new ResizeObserver(() => {
    const refit = overview;
    map.invalidateSize();
    if (refit) reset();
  });
  observer.observe(container);
  return {
    reset,
    dispose() {
      observer.disconnect();
      map.off("dragstart zoomstart", leaveOverview);
    },
  };
}
