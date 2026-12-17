<div align="center">

<h1>Alliance Auth Apps</h1>

[![python](https://img.shields.io/badge/python-3.11-blue)](https://www.python.org/)
[![django](https://img.shields.io/badge/django-5.2-blue)](https://www.djangoproject.com/)
[![CI/CD](https://github.com/AllianceAuth-Apps/allianceauth-app-directory/actions/workflows/ci-ci.yaml/badge.svg)](https://github.com/AllianceAuth-Apps/allianceauth-app-directory/actions/workflows/ci-ci.yaml)

The independent directory of community apps for Alliance Auth.

**[Visit the site](https://apps.allianceauth.org/)** · **[Installation](#installation)** · **[FAQ](https://apps.allianceauth.org/faq)** · **[Change Log](CHANGELOG.md)**

<img src="https://raw.githubusercontent.com/AllianceAuth-Apps/allianceauth-app-directory/main/assets/app_list.png" width="700" alt="Alliance Auth Apps list of all apps">
<br><br>

</div>

## Features

- **App catalog**: Browse all community apps and filter them, e.g. by category or author
- **Search**: Find apps by name, description, author or maintainer
- **App details**: See description, version, license and requirements at a glance
- **Dependencies**: See how apps depend on each other
- **Reviews**: Rate apps and give feedback to maintainers
- **Add your own app**: List your app in the directory
- **Verified ownership**: Admins confirm the owner of an app added by a user before it goes public

## Installation

This guide sets up your own instance of the site on an Ubuntu server. It uses `apps.example.com` as domain, please replace it with your own.

### Step 1 - Install system packages

You need Python 3.11 and MySQL 8.0.11 or newer. If your Ubuntu version does not offer Python 3.11, you need to install it from another source.

```shell
sudo apt install python3.11 python3.11-dev python3.11-venv build-essential pkg-config libmysqlclient-dev mysql-server git supervisor
```

### Step 2 - Create an Eve Online app

Create an app on [developers.eveonline.com](https://developers.eveonline.com/) with these settings:

- Type: Authentication only
- Callback: `https://apps.example.com/sso/callback`

### Step 3 - Create the database

Run these statements in MySQL with your own password:

```sql
CREATE USER 'allianceauth_appdir'@'localhost' IDENTIFIED BY 'PASSWORD';
CREATE DATABASE allianceauth_appdir CHARACTER SET utf8mb4;
GRANT ALL PRIVILEGES ON allianceauth_appdir.* TO 'allianceauth_appdir'@'localhost';
```

### Step 4 - Create the user and folders

Create a dedicated user for the site:

```shell
sudo adduser --disabled-login appdir
```

Create the folders for static files and uploaded icons:

```shell
sudo mkdir -p /var/www/appdir/static /var/www/appdir/media
```

Give the new user ownership of the folders:

```shell
sudo chown -R appdir:appdir /var/www/appdir
```

### Step 5 - Install the site

Switch to the new user:

```shell
sudo su - appdir
```

Create and activate a virtual environment:

```shell
python3.11 -m venv venv
source venv/bin/activate
```

Download the site:

```shell
git clone https://github.com/AllianceAuth-Apps/allianceauth-app-directory.git appdir
cd appdir
```

Install the Python packages:

```shell
pip install -U pip setuptools wheel
pip install -r requirements.txt
pip install mysqlclient gunicorn
```

### Step 6 - Configure the site

Create your local settings and URLs from the example files:

```shell
cp appdir/settings/local_example.py appdir/settings/local.py
cp appdir/urls/local_example.py appdir/urls/local.py
```

Then edit `appdir/settings/local.py`:

- Set `SECRET_KEY` to a long random value
- Enable `DATABASES` and enter your database password
- Enter the client ID, client secret and callback URL of your Eve Online app
- Add or change these settings:

```python
ALLOWED_HOSTS = ["apps.example.com"]
CSRF_TRUSTED_ORIGINS = ["https://apps.example.com"]
SITE_URL = "https://apps.example.com"
STATIC_ROOT = "/var/www/appdir/static"
MEDIA_ROOT = "/var/www/appdir/media"
ESI_USER_CONTACT_EMAIL = "you@example.com"
```

See [Settings](#settings) for more options.

### Step 7 - Prepare the database and static files

Run these commands in `/home/appdir/appdir`:

```shell
python manage.py migrate
python manage.py createcachetable
python manage.py collectstatic
```

Create your admin user:

```shell
python manage.py createsuperuser
```

### Step 8 - Set up Supervisor

Create the file `/home/appdir/appdir/appdir_supervisor.conf`:

```ini
[program:appdir]
directory=/home/appdir/appdir
command=/home/appdir/venv/bin/gunicorn --bind 127.0.0.1:8000 appdir.wsgi
user=appdir
autostart=true
autorestart=true
stopasgroup=true
killasgroup=true
stderr_logfile=/home/appdir/appdir/log/gunicorn.err.log
stdout_logfile=/home/appdir/appdir/log/gunicorn.out.log
```

Switch back to your normal user:

```shell
exit
```

Link the configuration:

```shell
sudo ln -s /home/appdir/appdir/appdir_supervisor.conf /etc/supervisor/conf.d/
```

Start the site:

```shell
sudo supervisorctl update
```

### Step 9 - Set up the web server

Use either NGINX or Apache.

> [!NOTE]
> The examples don't include HTTPS. You need to add a certificate for your domain, e.g. with [Certbot](https://certbot.eff.org/).

<details>
<summary>NGINX</summary>

```nginx
server {
    listen 80;
    server_name apps.example.com;

    location = /favicon.ico { access_log off; log_not_found off; }

    location = /robots.txt {
        alias /var/www/appdir/static/robots.txt;
    }

    location /static/ {
        alias /var/www/appdir/static/;
        autoindex off;
    }

    location /media/ {
        alias /var/www/appdir/media/;
        autoindex off;
    }

    location / {
        include proxy_params;
        proxy_pass http://127.0.0.1:8000;
    }
}
```

</details>

<details>
<summary>Apache</summary>

Enable the proxy modules:

```shell
sudo a2enmod proxy proxy_http
```

Then add the site:

```apache
<VirtualHost *:80>
    ServerName apps.example.com

    ProxyPassMatch ^/static !
    ProxyPassMatch ^/media !
    ProxyPassMatch ^/robots.txt !

    ProxyPass / http://127.0.0.1:8000/
    ProxyPassReverse / http://127.0.0.1:8000/

    ProxyPreserveHost On

    Alias "/robots.txt" "/var/www/appdir/static/robots.txt"
    Alias "/static/" "/var/www/appdir/static/"
    Alias "/media/" "/var/www/appdir/media/"

    <Directory "/var/www/appdir/">
        Require all granted
    </Directory>
</VirtualHost>
```

</details>

### Step 10 - Add the first apps

Log in to `https://apps.example.com/admin/` with your admin user. Create at least one category and mark it as default.

Then switch to the `appdir` user and load the apps:

```shell
/home/appdir/venv/bin/python /home/appdir/appdir/manage.py appdir_run_batch
```

Most new apps are shown right away. Apps whose PyPI name could not be read from their repository stay hidden until you confirm them. To do that, select them on the admin site and run the action "Confirm selected apps".

To keep the apps up to date, add the batch to the crontab of the `appdir` user. This example updates all apps from PyPI every hour and looks for new apps every 6 hours:

```text
0 */6 * * * /home/appdir/venv/bin/python /home/appdir/appdir/manage.py appdir_run_batch --silent
30 * * * * /home/appdir/venv/bin/python /home/appdir/appdir/manage.py appdir_run_batch --silent --pypi-only
```

Looking for new apps more often is not recommended, because GitLab and other hosts limit the number of requests.

## Updating

Check the [change log](CHANGELOG.md) first. Then switch to the `appdir` user:

```shell
sudo su - appdir
```

Update the site:

```shell
source venv/bin/activate
cd appdir
git pull
pip install -U -r requirements.txt
python manage.py migrate
python manage.py collectstatic
```

Switch back to your normal user with `exit` and restart the site:

```shell
sudo supervisorctl restart appdir
```

## Deleted apps

When an app is deleted, `appdir_run_batch` does not add it again. Users can still add it again with the "Add new app" form, and admins with `appdir_import_pypi`.

Admins can see all deleted apps on the admin site under "Deleted apps". To let the batch add an app again, delete its entry there.

To also prevent users from adding an app with the form, add it to the `BLACKLIST` [setting](#settings).

## Permissions

Name | Purpose | Code
-- | -- | --
Can confirm app ownership | See unverified apps and confirm their ownership | `catalog.can_confirm_ownership`
Can view deleted app | See the deleted apps on the admin site | `catalog.view_deletedapp`
Can delete deleted app | Remove entries from the deleted apps, so that the batch can add these apps again | `catalog.delete_deletedapp`

## Settings

Name | Description | Default
-- | -- | --
`AUTHOR_MAPPING` | Merges different names of an author into one, e.g. `{"Main Name": ["other name"]}` | `{}`
`BLACKLIST` | List of PyPI names of apps that can not be added | Not set
`DEPENDENCIES_HIGHLIGHT_STYLE` | Highlight style on the Dependencies page | `"warning"`
`ESI_USER_CONTACT_EMAIL` | Contact email sent with requests to the Eve Online API. Set this to your own address. | Maintainer's address
`SITE_URL` | URL of your site, without a trailing slash | `"https://apps.allianceauth.org"`

## Management Commands

Name | Description
-- | --
`appdir_import_pypi` | Add one or more apps by their PyPI name. These apps are verified automatically.
`appdir_run_batch` | Add new apps from the [community creations](https://gitlab.com/allianceauth/community-creations) list and update all apps from PyPI. New apps are marked as verified if their repository declares the PyPI name. [Deleted apps](#deleted-apps) are not added again.

> [!TIP]
> Run any command with `-h` to see all options.

## Support & Contribution

For bugs and feature requests, please open an [issue](https://github.com/AllianceAuth-Apps/allianceauth-app-directory/issues). For questions, join our [Discord](https://discord.gg/zmh52wnfvM) server.

Contributions are welcome! Please discuss your idea on Discord first. To run the tests, install [tox](https://tox.wiki/) and run `tox`.

## Credits

"EVE", "EVE Online", "CCP", and all related logos and images are trademarks or registered trademarks of CCP hf.
