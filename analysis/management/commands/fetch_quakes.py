from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from pathlib import Path
from analysis.utils import fetch_csv_to_data

class Command(BaseCommand):
	help = 'Fetch earthquakes CSV into data/earthquakes.csv'

	def add_arguments(self, parser):
		parser.add_argument('--url', type=str, help='CSV URL to download. Defaults to settings.DATA_SOURCE_URL')

	def handle(self, *args, **options):
		url = options.get('url') or getattr(settings, 'DATA_SOURCE_URL', '')
		if not url:
			raise CommandError('No URL provided. Pass --url or set settings.DATA_SOURCE_URL')
		path = fetch_csv_to_data(url)
		self.stdout.write(self.style.SUCCESS(f'Downloaded to {path}')) 