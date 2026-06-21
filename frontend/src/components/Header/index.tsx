import React from 'react';
import { Layout, Breadcrumb, Avatar, Dropdown, Space } from 'antd';
import { UserOutlined } from '@ant-design/icons';
import { useLocation } from 'react-router-dom';
import { routes } from '@/router';

const { Header } = Layout;

const AppHeader: React.FC = () => {
  const location = useLocation();

  const currentRoute = routes.find((r) => r.path === location.pathname);

  const userMenuItems = [
    {
      key: '1',
      label: '个人中心',
    },
    {
      key: '2',
      label: '退出登录',
    },
  ];

  return (
    <Header
      style={{
        background: '#fff',
        padding: '0 24px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        boxShadow: '0 1px 4px rgba(0,21,41,.08)',
      }}
    >
      <Breadcrumb style={{ margin: '16px 0' }}>
        <Breadcrumb.Item>首页</Breadcrumb.Item>
        <Breadcrumb.Item>{currentRoute?.label || '页面'}</Breadcrumb.Item>
      </Breadcrumb>
      <Dropdown menu={{ items: userMenuItems }} placement="bottomRight">
        <Space style={{ cursor: 'pointer' }}>
          <Avatar icon={<UserOutlined />} />
          <span>管理员</span>
        </Space>
      </Dropdown>
    </Header>
  );
};

export default AppHeader;
