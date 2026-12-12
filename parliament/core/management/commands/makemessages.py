from django.core.management.commands import makemessages


class Command(makemessages.Command):

    ignore_dirs = [
        'bower_components', 'build', 'design', 'imports', 'jsi18n', 'local',
        'node_modules', 'staticfiles', 'tests', 'vendor',
    ]

    def handle(self, *args, **options):
        options['ignore_patterns'] = options['ignore_patterns'] + self.ignore_dirs
        options['no_obsolete'] = True
        if options['domain'] == 'django' and not options['extensions']:
            options['extensions'] = ['html', 'inc', 'mjml', 'py', 'txt']
        super().handle(*args, **options)
