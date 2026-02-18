import pandas as pd
from pathlib import Path
from datetime import datetime
import requests

DATA_PATH = Path(__file__).resolve().parents[1] / 'data' / 'earthquakes.csv'
AFAD_ENDPOINT = 'https://deprem.afad.gov.tr/apiv2/event/filter'

EXPECTED_COLUMNS = {
	'latitude': ['lat', 'latitude', 'enlem'],
	'longitude': ['lon', 'lng', 'longitude', 'boylam'],
	'date': ['date', 'time', 'tarih', 'datetime'],
	'magnitude': ['magnitude', 'mag', 'ml', 'mw', 'mb', 'büyüklük'],
	'depth': ['depth', 'derinlik']
}


def _coalesce_columns(df: pd.DataFrame, candidates: list[str]) -> str | None:
	for name in candidates:
		if name in df.columns:
			return name
	return None


def load_data(csv_path: Path | None = None) -> pd.DataFrame:
	path = Path(csv_path) if csv_path else DATA_PATH
	if not path.exists():
		return pd.DataFrame(columns=['date', 'magnitude', 'depth', 'latitude', 'longitude', 'place'])
	df = pd.read_csv(path)
	df.columns = [c.strip().lower() for c in df.columns]
	lat_col = _coalesce_columns(df, EXPECTED_COLUMNS['latitude'])
	lon_col = _coalesce_columns(df, EXPECTED_COLUMNS['longitude'])
	date_col = _coalesce_columns(df, EXPECTED_COLUMNS['date'])
	mag_col = _coalesce_columns(df, EXPECTED_COLUMNS['magnitude'])
	depth_col = _coalesce_columns(df, EXPECTED_COLUMNS['depth'])
	place_col = 'place' if 'place' in df.columns else ('il' if 'il' in df.columns else None)

	df = df.rename(columns={
		lat_col: 'latitude',
		lon_col: 'longitude',
		date_col: 'date',
		mag_col: 'magnitude',
		depth_col: 'depth',
		place_col: 'place' if place_col else None
	})
	if 'date' in df.columns:
		try:
			df['date'] = pd.to_datetime(df['date'])
		except Exception:
			df['date'] = pd.to_datetime(df['date'], dayfirst=True, errors='coerce')
	for col in ['magnitude', 'depth', 'latitude', 'longitude']:
		if col in df.columns:
			df[col] = pd.to_numeric(df[col], errors='coerce')
	df = df.dropna(subset=[c for c in ['date', 'latitude', 'longitude'] if c in df.columns])
	return df


def filter_by_date(df: pd.DataFrame, start: str | None, end: str | None) -> pd.DataFrame:
	if start:
		start_dt = pd.to_datetime(start)
		df = df[df['date'] >= start_dt]
	if end:
		end_dt = pd.to_datetime(end)
		df = df[df['date'] <= end_dt]
	return df


def fetch_csv_to_data(url: str, dest: Path | None = None) -> Path:
	"""Download CSV from URL and save to data/earthquakes.csv (overwrite)."""
	destination = Path(dest) if dest else DATA_PATH
	destination.parent.mkdir(parents=True, exist_ok=True)
	with requests.get(url, stream=True, timeout=60) as r:
		r.raise_for_status()
		with open(destination, 'wb') as f:
			for chunk in r.iter_content(chunk_size=8192):
				if chunk:
					f.write(chunk)
	return destination


def save_uploaded_csv(file_obj, dest: Path | None = None) -> Path:
	"""Persist uploaded file to data/earthquakes.csv."""
	destination = Path(dest) if dest else DATA_PATH
	destination.parent.mkdir(parents=True, exist_ok=True)
	with open(destination, 'wb') as out:
		for chunk in file_obj.chunks() if hasattr(file_obj, 'chunks') else [file_obj.read()]:
			out.write(chunk)
	return destination


def fetch_afad_json(start: str, end: str, minmag: float | None = None, limit: int | None = None, orderby: str | None = None) -> list[dict]:
	"""Call AFAD filter API and return list of events."""
	params = {'start': start, 'end': end}
	if minmag is not None:
		params['min'] = str(minmag)
	if limit is not None:
		params['limit'] = str(limit)
	if orderby:
		params['orderby'] = orderby
	try:
		r = requests.get(AFAD_ENDPOINT, params=params, timeout=60)
		r.raise_for_status()
		data = r.json()
		return data if isinstance(data, list) else data.get('data', [])
	except Exception:
		r = requests.post(AFAD_ENDPOINT, json=params, timeout=60)
		r.raise_for_status()
		data = r.json()
		return data if isinstance(data, list) else data.get('data', [])


def normalize_afad(events: list[dict]) -> pd.DataFrame:
	if not events:
		return pd.DataFrame(columns=['date', 'magnitude', 'depth', 'latitude', 'longitude', 'place'])
	df = pd.json_normalize(events)
	column_map = {}
	for src in ['time', 'date', 'eventDate', 'eventTime', 'origintime']:
		if src in df.columns:
			column_map[src] = 'date'; break
	for src in ['mag', 'magnitude', 'md', 'ml', 'mw']:
		if src in df.columns:
			column_map[src] = 'magnitude'; break
	for src in ['depth', 'derinlik']:
		if src in df.columns:
			column_map[src] = 'depth'; break
	for src in ['lat', 'latitude', 'enlem']:
		if src in df.columns:
			column_map[src] = 'latitude'; break
	for src in ['lon', 'longitude', 'boylam']:
		if src in df.columns:
			column_map[src] = 'longitude'; break
	for src in ['title', 'location', 'place', 'il', 'region']:
		if src in df.columns:
			column_map[src] = 'place'; break
	if column_map:
		df = df.rename(columns=column_map)
	if 'date' in df.columns:
		try:
			df['date'] = pd.to_datetime(df['date'])
		except Exception:
			df['date'] = pd.to_datetime(df['date'], dayfirst=True, errors='coerce')
	for col in ['magnitude', 'depth', 'latitude', 'longitude']:
		if col in df.columns:
			df[col] = pd.to_numeric(df[col], errors='coerce')
	keep = [c for c in ['date', 'magnitude', 'depth', 'latitude', 'longitude', 'place'] if c in df.columns]
	return df[keep]


def fetch_afad_to_csv(start: str, end: str, minmag: float | None = None, limit: int | None = None, orderby: str | None = None, dest: Path | None = None) -> Path:
	events = fetch_afad_json(start, end, minmag=minmag, limit=limit, orderby=orderby)
	df = normalize_afad(events)
	destination = Path(dest) if dest else DATA_PATH
	destination.parent.mkdir(parents=True, exist_ok=True)
	df.to_csv(destination, index=False)
	return destination 