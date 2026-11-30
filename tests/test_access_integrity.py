from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from blog.models import Category, Comment, Post


@pytest.fixture
def records(db):
    users = get_user_model()
    owner = users.objects.create_user(username='local_owner')
    stranger = users.objects.create_user(username='local_stranger')
    category = Category.objects.create(
        title='Category', description='Description', slug='local-category',
    )
    post = Post.objects.create(
        title='Original title', text='Original body', author=owner,
        category=category, pub_date=timezone.now() - timedelta(days=1),
    )
    return owner, stranger, category, post


@pytest.mark.parametrize('hidden', ('post', 'category', 'future'))
def test_only_author_can_see_hidden_post(records, hidden):
    owner, stranger, category, post = records
    if hidden == 'post':
        post.is_published = False
    elif hidden == 'category':
        category.is_published = False
        category.save()
    else:
        post.pub_date = timezone.now() + timedelta(days=1)
    post.save()
    client = Client()
    url = reverse('blog:post_detail', args=[post.pk])
    assert client.get(url).status_code == 404
    client.force_login(stranger)
    assert client.get(url).status_code == 404
    client.force_login(owner)
    assert client.get(url).status_code == 200
    profile_url = reverse('blog:profile', args=[owner.username])
    assert post in client.get(profile_url).context['page_obj']
    client.force_login(stranger)
    assert post not in client.get(profile_url).context['page_obj']


def test_other_user_cannot_edit_or_delete_post(records):
    owner, stranger, category, post = records
    client = Client()
    client.force_login(stranger)
    client.post(reverse('blog:edit_post', args=[post.pk]), {
        'title': 'Tampered', 'text': 'Changed', 'author': stranger.pk,
        'category': category.pk, 'pub_date': '2020-01-01T12:00',
    })
    client.post(reverse('blog:delete_post', args=[post.pk]))
    post.refresh_from_db()
    assert post.title == 'Original title'
    assert post.author == owner


def test_delete_requires_post_and_csrf(records):
    owner, _, _, post = records
    url = reverse('blog:delete_post', args=[post.pk])
    strict = Client(enforce_csrf_checks=True)
    strict.force_login(owner)
    assert strict.get(url).status_code == 200
    assert Post.objects.filter(pk=post.pk).exists()
    assert strict.post(url).status_code == 403
    assert Post.objects.filter(pk=post.pk).exists()
    client = Client()
    client.force_login(owner)
    assert client.post(url).status_code == 302
    assert not Post.objects.filter(pk=post.pk).exists()


def test_comment_cannot_move_to_another_post(records):
    owner, _, category, post = records
    other = Post.objects.create(
        title='Other', text='Other', category=category, author=owner,
        pub_date=timezone.now(),
    )
    comment = Comment.objects.create(text='Original', author=owner, post=post)
    client = Client()
    client.force_login(owner)
    url = reverse('blog:edit_comment', args=[other.pk, comment.pk])
    assert client.post(url, {'text': 'Tampered'}).status_code == 404
    comment.refresh_from_db()
    assert comment.text == 'Original'
    assert comment.post == post


def test_comment_author_and_parent_are_not_client_editable(records):
    owner, stranger, _, post = records
    client = Client()
    client.force_login(stranger)
    assert client.post(reverse('blog:add_comment', args=[post.pk]), {
        'text': 'New comment', 'author': owner.pk, 'post': 999999,
    }).status_code == 302
    comment = Comment.objects.get(text='New comment')
    assert comment.author == stranger
    assert comment.post == post
    client.force_login(owner)
    assert client.post(
        reverse('blog:delete_comment', args=[post.pk, comment.pk]),
    ).status_code == 404
    assert Comment.objects.filter(pk=comment.pk).exists()


def test_profile_cannot_grant_staff_permissions(records):
    owner, _, _, _ = records
    client = Client()
    client.force_login(owner)
    assert client.post(reverse('blog:edit_profile'), {
        'username': owner.username, 'first_name': 'New', 'last_name': 'Name',
        'email': 'local@example.test', 'is_staff': 'on',
        'is_superuser': 'on',
    }).status_code == 302
    owner.refresh_from_db()
    assert owner.first_name == 'New'
    assert not owner.is_staff
    assert not owner.is_superuser


def test_edit_username_has_a_public_profile(records):
    owner, stranger, _, _ = records
    owner.username = 'edit'
    owner.save()
    url = reverse('blog:profile', args=[owner.username])
    client = Client()
    response = client.get(url)
    assert response.status_code == 200
    assert response.context['profile'] == owner
    client.force_login(stranger)
    response = client.get(url)
    assert response.status_code == 200
    assert response.context['profile'] == owner
    assert reverse('blog:edit_profile') != url
