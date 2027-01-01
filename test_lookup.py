import importlib
import importlib.util
import sys
import types
import unittest


def _install_discord_stubs():
    discord_module = types.ModuleType('discord')

    class _Intents:
        def __init__(self):
            self.members = False
            self.message_content = False

        @staticmethod
        def default():
            return _Intents()

    class _Forbidden(Exception):
        pass

    discord_module.Intents = _Intents
    discord_module.Forbidden = _Forbidden
    sys.modules['discord'] = discord_module

    ext_module = types.ModuleType('discord.ext')
    commands_module = types.ModuleType('discord.ext.commands')

    class _BadArgument(Exception):
        pass

    class _MemberConverter:
        async def convert(self, ctx, user):
            return None

    class _Bot:
        def __init__(self, *args, **kwargs):
            self.user = None

        def event(self, func):
            return func

        def command(self, *args, **kwargs):
            def decorator(func):
                return func
            return decorator

        def run(self, *args, **kwargs):
            return None

    commands_module.Bot = _Bot
    commands_module.BadArgument = _BadArgument
    commands_module.MemberConverter = _MemberConverter
    sys.modules['discord.ext'] = ext_module
    sys.modules['discord.ext.commands'] = commands_module
    ext_module.commands = commands_module


def _install_dotenv_stub():
    dotenv_module = types.ModuleType('dotenv')

    def _load_dotenv():
        return None

    dotenv_module.load_dotenv = _load_dotenv
    sys.modules['dotenv'] = dotenv_module


if importlib.util.find_spec('discord') is None:
    _install_discord_stubs()

if importlib.util.find_spec('dotenv') is None:
    _install_dotenv_stub()

main = importlib.import_module('main')


class LookupTests(unittest.TestCase):
    def test_lookup_returns_all_matches(self):
        dataset = {
            'acid blast': '/a',
            'blast shield': '/b',
            'sneak': '/c',
        }

        result = main.lookup('https://example.com', dataset, 'blast', item_name='skill', ignore_keys=())

        self.assertIsInstance(result, str)
        self.assertEqual(
            result,
            'Here is the info for [acid-blast](https://example.com/a)\n'
            'Here is the info for [blast-shield](https://example.com/b)',
        )

    def test_lookup_empty_query_unchanged(self):
        result = main.lookup('https://example.com/ref', {'x': '/x'}, '', item_name='skill', ignore_keys=())

        self.assertIsInstance(result, str)
        self.assertEqual(result, 'Here is the [Skill](https://example.com/ref) reference.')

    def test_lookup_not_found_unchanged(self):
        result = main.lookup('https://example.com/ref', {'x': '/x'}, 'zzz', item_name='skill', ignore_keys=())

        self.assertIsInstance(result, str)
        self.assertEqual(
            result,
            "I couldn't find that skill. "
            'Check and see if it is in one of these sections: '
            '[Skill](https://example.com/ref)',
        )


class RoleTests(unittest.IsolatedAsyncioTestCase):
    async def test_role_search_returns_matches_from_multiple_sections(self):
        class FakeCtx:
            def __init__(self):
                self.messages = []

            async def send(self, message):
                self.messages.append(message)

        ctx = FakeCtx()

        await main.role(ctx, 'mage')

        self.assertEqual(len(ctx.messages), 1)
        response = ctx.messages[0]
        self.assertIn(
            '[mage](https://github.com/jauntyjocularjay/D20Resources/tree/master/modern/classes.md#mage)',
            response,
        )
        self.assertIn(
            '[techno-mage](https://github.com/jauntyjocularjay/D20Resources/tree/master/arcana/classes.md#techno-mage)',
            response,
        )


if __name__ == '__main__':
    unittest.main()
