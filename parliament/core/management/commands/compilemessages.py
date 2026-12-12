from django.core.management import call_command
from django.core.management.commands import compilemessages


class Command(compilemessages.Command):
    help = "Compiles .po files to .mo, and to the JavaScript catalogs in static/jsi18n."

    def handle(self, **options):
        options['ignore_patterns'] = [*options['ignore_patterns'], '.*']
        super().handle(**options)
        call_command('compilejsi18n', verbosity=options['verbosity'])
