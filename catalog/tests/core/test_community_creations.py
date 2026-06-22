from http import HTTPStatus

import pook

from django.test import override_settings

from catalog.core import community_creations
from catalog.tests.helpers import NoSocketsTestCase

PACKAGE_PATH = "appdir.catalog.core"

md_text = """
# Repos

## Alpha<a name="alpha"></a>
- [colcrunch / fittings](https://gitlab.com/colcrunch/fittings) - abc.
- [Erik Kalkoken / aa-freight](https://gitlab.com/ErikKalkoken/aa-freight.git) - efg

## Bravo<a name="bravo"></a>
- [Erik Kalkoken / aa-moonmining](https://gitlab.com/ErikKalkoken/aa-moonmining) - hij
"""


class TestCommunityCreations(NoSocketsTestCase):
    @pook.on
    def test_should_identify_all_repos(self):
        # given
        pook.get(
            "https://gitlab.com/allianceauth/community-creations/-/raw/master/README.md",
            reply=HTTPStatus.OK,
            response_body=md_text,
        )

        # when
        result = community_creations.repositories()

        # then
        repos = {obj.name: obj for obj in result}
        self.assertSetEqual(
            set(repos.keys()), {"fittings", "aa-freight", "aa-moonmining"}
        )

    @override_settings(BLACKLIST=["aa-freight"])
    @pook.on
    def test_should_ignore_repos_from_blacklist(self):
        # given
        pook.get(
            "https://gitlab.com/allianceauth/community-creations/-/raw/master/README.md",
            reply=HTTPStatus.OK,
            response_body=md_text,
        )

        # when
        result = community_creations.repositories()

        # then
        repos = {obj.name: obj for obj in result}
        self.assertSetEqual(set(repos.keys()), {"fittings", "aa-moonmining"})
