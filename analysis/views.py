from django.shortcuts import render, redirect

from .utils import load_data, filter_by_date, fetch_afad_to_csv, fetch_afad_json, normalize_afad
import plotly.express as px
import folium
from folium.plugins import HeatMap
from django.utils.safestring import mark_safe
import pandas as pd
from django.contrib import messages
from django.conf import settings
from datetime import datetime, timedelta


def index(request):
	return render(request, 'index.html')


def _render_folium_map(df):
	if df.empty:
		m = folium.Map(location=[39.0, 35.0], zoom_start=5)
		return m._repr_html_()
	m = folium.Map(location=[df['latitude'].mean(), df['longitude'].mean()], zoom_start=5)
	for _, r in df.iterrows():
		if pd.notna(r['latitude']) and pd.notna(r['longitude']):
			folium.CircleMarker(location=[r['latitude'], r['longitude']], radius=3, color='#dc3545', fill=True, fill_opacity=0.6).add_to(m)
	heat_data = df[['latitude', 'longitude']].dropna().values.tolist()
	if len(heat_data) > 0:
		HeatMap(heat_data, radius=12, blur=15, min_opacity=0.3).add_to(m)
	return m._repr_html_()


def analysis_view(request):
	df = load_data()
	start = request.GET.get('start')
	end = request.GET.get('end')
	if not df.empty:
		df = filter_by_date(df, start, end)
		df['year'] = df['date'].dt.year
		by_year = df.groupby('year').size().reset_index(name='count')
		fig_years = px.bar(by_year, x='year', y='count', title='Yıllara Göre Deprem Sayısı')
		chart_years = fig_years.to_html(full_html=False)

		fig_mag = px.histogram(df, x='magnitude', nbins=30, title='Büyüklük Dağılımı')
		chart_magnitude = fig_mag.to_html(full_html=False)

		fig_depth = px.histogram(df, x='depth', nbins=30, title='Derinlik Histogramı')
		chart_depth = fig_depth.to_html(full_html=False)

		folium_map = _render_folium_map(df)
	else:
		chart_years = chart_magnitude = chart_depth = "<div class='text-muted'>Veri bulunamadı. Lütfen AFAD formunu kullanın.</div>"
		folium_map = _render_folium_map(df)

	context = {
		'start': start,
		'end': end,
		'chart_years': mark_safe(chart_years),
		'chart_magnitude': mark_safe(chart_magnitude),
		'chart_depth': mark_safe(chart_depth),
		'folium_map': mark_safe(folium_map),
	}
	return render(request, 'analysis.html', context)


def fetch_afad(request):
	if request.method != 'POST':
		return redirect('analysis')
	start = request.POST.get('afad_start')
	end = request.POST.get('afad_end')
	minmag = request.POST.get('afad_minmag')
	limit = request.POST.get('afad_limit')
	orderby = request.POST.get('afad_orderby')
	minmag_val = float(minmag) if (minmag and minmag.strip()) else None
	limit_val = int(limit) if (limit and limit.strip()) else None
	if not start or not end:
		messages.error(request, 'Lütfen başlangıç ve bitiş tarihi giriniz.')
		return redirect('analysis')
	try:
		fetch_afad_to_csv(start, end, minmag=minmag_val, limit=limit_val, orderby=orderby or None)
		messages.success(request, 'AFAD verileri indirildi ve kaydedildi.')
	except Exception as e:
		messages.error(request, f'AFAD hatası: {e}')
	return redirect('analysis')


def statistics_view(request):
	# Determine time window
	window = request.GET.get('window', '1d')
	now = datetime.utcnow()
	if window == '1h':
		start_dt = now - timedelta(hours=1)
	elif window == '1w':
		start_dt = now - timedelta(weeks=1)
	else:
		start_dt = now - timedelta(days=1)
	start_iso = start_dt.replace(microsecond=0).isoformat()
	end_iso = now.replace(microsecond=0).isoformat()
	# Fetch latest events from AFAD without requiring manual fetch
	try:
		events = fetch_afad_json(start=start_iso, end=end_iso, limit=1000, orderby='timedesc')
		df = normalize_afad(events)
	except Exception:
		# fallback to existing CSV if AFAD fails
		df = load_data()
	# summaries
	if df.empty:
		context = {
			'avg_mag': '-',
			'avg_depth': '-',
			'top_cities': [],
			'top_quakes': [],
			'active_window': window,
		}
		return render(request, 'statistics.html', context)
	avg_mag = round(df['magnitude'].dropna().mean(), 2) if 'magnitude' in df else None
	avg_depth = round(df['depth'].dropna().mean(), 2) if 'depth' in df else None
	if 'place' in df.columns:
		city_counts = df['place'].dropna().astype(str).str.strip().value_counts().head(10)
		top_cities = list(city_counts.items())
	else:
		top_cities = []
	cols = [c for c in ['date', 'magnitude', 'place'] if c in df.columns]
	if 'magnitude' in cols:
		top_quakes_df = df.sort_values('magnitude', ascending=False)[cols].head(10)
		top_quakes = [
			{
				'date': r['date'].to_pydatetime().strftime('%Y-%m-%d %H:%M:%S') if hasattr(r['date'], 'to_pydatetime') else str(r['date']),
				'magnitude': round(float(r['magnitude']), 2) if pd.notna(r['magnitude']) else None,
				'place': r.get('place', '') if isinstance(r, dict) else (r['place'] if 'place' in cols else '')
			}
			for _, r in top_quakes_df.iterrows()
		]
	else:
		top_quakes = []
	context = {
		'avg_mag': avg_mag,
		'avg_depth': avg_depth,
		'top_cities': top_cities,
		'top_quakes': top_quakes,
		'active_window': window,
	}
	return render(request, 'statistics.html', context)


def forecast_view(request):
	# Placeholder; Prophet integration optional later
	return render(request, 'forecast.html', {'forecast_chart': "<div class='text-muted'>Yakında...</div>"})
