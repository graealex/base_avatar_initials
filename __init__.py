from . import models


def post_init_hook(env):
    # Odoo stores a generated avatar as the picture of every new internal user;
    # those are replaced, real pictures are left alone.
    env["avatar.mixin"]._avatar_regenerate_stored()


def uninstall_hook(env):
    env["avatar.mixin"].with_context(avatar_single_initial=True)._avatar_regenerate_stored()
