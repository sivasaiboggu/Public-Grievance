"use client";

import { useEffect, useRef, useState } from "react";
import type L from "leaflet";
import { MapPin, Navigation, Search } from "lucide-react";
import styles from "./LocationPicker.module.css";

interface LocationPickerProps {
  latitude: number | null;
  longitude: number | null;
  accuracy: number | null;
  locationSource: "manual" | "device";
  landmark: string;
  onLocationChange: (
    lat: number,
    lng: number,
    source: "manual" | "device",
    accuracy?: number | null,
  ) => void;
  onLandmarkChange: (text: string) => void;
}

function valid(lat: number, lng: number) {
  return Number.isFinite(lat) && Number.isFinite(lng) && Math.abs(lat) <= 90 && Math.abs(lng) <= 180;
}

export function LocationPicker(props: LocationPickerProps) {
  const { latitude, longitude, accuracy, locationSource, landmark } = props;
  const [manual, setManual] = useState(false);
  const [lat, setLat] = useState(String(latitude ?? ""));
  const [lng, setLng] = useState(String(longitude ?? ""));
  const [pending, busy] = useState("");
  const [message, inform] = useState("");
  const [mapError, setMapError] = useState(false);
  const generation = useRef(0);
  const controller = useRef<AbortController | null>(null);
  const container = useRef<HTMLDivElement>(null);
  const latest = useRef(props);
  const [view, setView] = useState<{ map: L.Map; leaf: typeof L }>();
  const chosen = latitude !== null && longitude !== null;
  useEffect(() => {
    latest.current = props;
  }, [props]);

  function cancel() {
    generation.current++;
    controller.current?.abort();
    controller.current = null;
    busy("");
  }
  function choose(a: number, b: number, precision: number | null = null) {
    cancel();
    if (!valid(a, b)) {
      inform("Check the coordinates. Latitude must be within ±90 and longitude within ±180.");
      return;
    }
    latest.current.onLocationChange(a, b, precision === null ? "manual" : "device", precision);
    setLat(String(a));
    setLng(String(b));
    inform("");
  }
  function locate() {
    cancel();
    if (!navigator.geolocation) {
      inform("Location is unavailable. Choose a pin or enter coordinates.");
      return;
    }
    const token = generation.current;
    busy("Finding your location…");
    navigator.geolocation.getCurrentPosition(
      (position) => {
        if (token !== generation.current) return;
        const { latitude, longitude, accuracy } = position.coords;
        choose(latitude, longitude, accuracy);
      },
      (error) => {
        if (token !== generation.current) return;
        busy("");
        inform(
          (error.code === 1 ? "Location permission denied." : "Could not get your position.") +
            " Tap the map, search or enter coordinates.",
        );
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 15000 },
    );
  }

  useEffect(() => {
    const token = generation.current;
    // Reuse a prior grant only. The first permission prompt follows a deliberate tap.
    if (!chosen && navigator.permissions?.query) {
      navigator.permissions
        .query({ name: "geolocation" })
        .then((permission) => {
          if (permission.state === "granted" && generation.current === token) locate();
        })
        .catch(() => {
          /* The explicit location button remains available. */
        });
    }
    return () => {
      generation.current++;
      controller.current?.abort();
    };
  }, []);

  useEffect(() => {
    let alive = true;
    let map: L.Map | undefined;
    let observer: ResizeObserver | undefined;
    import("leaflet")
      .then((leaf) => {
        if (!alive || !container.current) return;
        const node = container.current;
        // Kochi is a viewport only. Never submit a default point.
        map = leaf.map(node, { center: [9.97, 76.28], zoom: 12, scrollWheelZoom: false });
        leaf
          .tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
            maxZoom: 19,
            attribution:
              '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>',
          })
          .on("tileerror", () => {
            if (alive) setMapError(true);
          })
          .addTo(map);
        map.on("click", (e: L.LeafletMouseEvent) => choose(e.latlng.lat, e.latlng.wrap().lng));
        observer = new ResizeObserver(() => map?.invalidateSize({ pan: false }));
        observer.observe(node);
        setView({ map, leaf });
      })
      .catch(() => {
        if (alive) setMapError(true);
      });
    return () => {
      alive = false;
      observer?.disconnect();
      map?.remove();
    };
  }, []);

  useEffect(() => {
    if (!view || latitude === null || longitude === null || !valid(latitude, longitude)) return;
    const { map, leaf } = view;
    const point = leaf.latLng(latitude, longitude);
    const icon = leaf.divIcon({ className: styles.pin, iconSize: [28, 28], iconAnchor: [14, 28] });
    const marker = leaf.marker(point, { draggable: true, icon, title: "Report location" }).addTo(map);
    marker.on("dragstart", cancel);
    marker.on("dragend", () => {
      const p = marker.getLatLng().wrap();
      choose(p.lat, p.lng);
    });
    const circle =
      accuracy !== null && accuracy > 0 ? leaf.circle(point, { radius: accuracy }).addTo(map) : null;
    map.setView(point, Math.max(16, map.getZoom()), { animate: false });
    return () => {
      marker.remove();
      circle?.remove();
    };
  }, [view, latitude, longitude, accuracy]);

  async function lookup(reverse = false) {
    cancel();
    const token = generation.current;
    const request = new AbortController();
    controller.current = request;
    const timer = setTimeout(() => request.abort(), 10000);
    busy(reverse ? "Finding the street…" : "Finding the address…");
    const url = reverse
      ? "reverse?format=jsonv2&lat=" + latitude + "&lon=" + longitude
      : "search?format=jsonv2&limit=1&q=" + encodeURIComponent(landmark.trim());
    try {
      const response = await fetch("https://nominatim.openstreetmap.org/" + url, {
        signal: request.signal,
      });
      if (!response.ok) throw Error();
      const result = await response.json();
      if (token !== generation.current) return;
      if (reverse) {
        if (typeof result?.display_name !== "string") throw Error();
        props.onLandmarkChange(result.display_name.split(",").slice(0, 3).join(",").slice(0, 240));
        inform("Check the street name before continuing.");
      } else {
        const match = result?.[0];
        if (!match?.lat || !match.lon) throw Error();
        choose(Number(match.lat), Number(match.lon));
      }
    } catch {
      if (token === generation.current)
        inform("Address lookup unavailable or no match. Check the pin or use manual coordinates.");
    } finally {
      clearTimeout(timer);
      if (token === generation.current) busy("");
    }
  }

  return (
    <section className={styles.picker} aria-label="Report location">
      <div className={styles.row}>
        <button type="button" className="btn-secondary" onClick={locate} disabled={!!pending}>
          <Navigation size={17} />
          Use my current location
        </button>
        {pending && (
          <button type="button" className="btn-secondary" onClick={cancel}>
            Cancel
          </button>
        )}
      </div>
      <div role="status">{pending || message}</div>
      <div ref={container} className={styles.map} aria-label="Tap to place a pin or drag it to adjust" />
      {mapError && (
        <small>Some map tiles could not load. You can still use GPS or manual coordinates.</small>
      )}
      {chosen && (
        <strong>
          <MapPin size={16} /> {latitude.toFixed(5)}, {longitude.toFixed(5)} ·{" "}
          {locationSource === "device" ? "Device" : "Selected pin"}
          {accuracy !== null && " · ±" + Math.ceil(accuracy) + " m"}
          {accuracy !== null && accuracy > 100 && " · Low accuracy, check the pin."}
        </strong>
      )}
      <label htmlFor="landmark-input">Landmark or street (required)</label>
      <div className={styles.row}>
        <input
          id="landmark-input"
          value={landmark}
          maxLength={240}
          placeholder="Street and nearby landmark"
          onChange={(e) => {
            if (controller.current) cancel();
            props.onLandmarkChange(e.target.value);
          }}
        />
        <button
          type="button"
          className="btn-secondary"
          disabled={!landmark.trim() || !!pending}
          onClick={() => lookup()}
        >
          <Search size={16} />
          Search address
        </button>
        {chosen && !landmark.trim() && (
          <button type="button" className="btn-secondary" disabled={!!pending} onClick={() => lookup(true)}>
            Use address at pin
          </button>
        )}
      </div>
      <small>
        Address lookup sends the entered place or selected point to OpenStreetMap. You can also type the
        landmark yourself.
      </small>
      <button
        type="button"
        className="btn-secondary"
        aria-expanded={manual}
        onClick={() => {
          cancel();
          setManual(!manual);
        }}
      >
        Enter coordinates manually
      </button>
      {manual && (
        <form
          className={styles.row}
          onSubmit={(e) => {
            e.preventDefault();
            if (!lat.trim() || !lng.trim()) return;
            choose(Number(lat), Number(lng));
          }}
        >
          <label>
            Latitude
            <input
              type="number"
              step="any"
              required
              min="-90"
              max="90"
              value={lat}
              onChange={(e) => setLat(e.target.value)}
            />
          </label>
          <label>
            Longitude
            <input
              type="number"
              step="any"
              required
              min="-180"
              max="180"
              value={lng}
              onChange={(e) => setLng(e.target.value)}
            />
          </label>
          <button type="submit" className="btn-secondary">
            Apply coordinates
          </button>
        </form>
      )}
    </section>
  );
}
