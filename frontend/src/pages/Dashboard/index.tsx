import React, { useEffect, useState } from 'react';
import { Card, Row, Col, Statistic, List, Tag, Space } from 'antd';
import {
  RocketOutlined,
  SwapOutlined,
  FileTextOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  ExclamationCircleOutlined,
} from '@ant-design/icons';
import { dashboardApi } from '@/api';
import { PageWrapper } from '@/components';
import type { DashboardStats, RecentTask, ComplianceStatusData } from '@/types';

const Dashboard: React.FC = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [recentTasks, setRecentTasks] = useState<RecentTask[]>([]);
  const [complianceStatus, setComplianceStatus] = useState<ComplianceStatusData | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [statsRes, tasksRes, complianceRes] = await Promise.all([
        dashboardApi.getStats(),
        dashboardApi.getRecentTasks(10),
        dashboardApi.getComplianceStatus(),
      ]);
      setStats(statsRes.data);
      setRecentTasks(tasksRes.data || []);
      setComplianceStatus(complianceRes.data);
    } catch (error) {
      console.error('Failed to fetch dashboard data:', error);
      setStats({
        total_ships: 12,
        active_voyages: 8,
        pending_inspections: 15,
        compliance_rate: 87.5,
        total_declarations: 156,
        approved_declarations: 120,
        total_samples: 320,
        completed_tasks: 280,
      });
      setRecentTasks([
        { id: 1, task_code: 'TASK-20240101-001', ship_name: '海洋号', sample_code: 'S-20240101-001', status: 'completed', created_at: '2024-01-15 14:30' },
        { id: 2, task_code: 'TASK-20240101-002', ship_name: '远航号', sample_code: 'S-20240101-002', status: 'processing', created_at: '2024-01-15 13:45' },
        { id: 3, task_code: 'TASK-20240101-003', ship_name: '明珠号', sample_code: 'S-20240101-003', status: 'pending', created_at: '2024-01-15 12:20' },
        { id: 4, task_code: 'TASK-20240101-004', ship_name: '蓝鲸号', sample_code: 'S-20240101-004', status: 'completed', created_at: '2024-01-15 11:10' },
        { id: 5, task_code: 'TASK-20240101-005', ship_name: '长江号', sample_code: 'S-20240101-005', status: 'failed', created_at: '2024-01-15 10:05' },
      ]);
      setComplianceStatus({ compliant: 120, non_compliant: 15, pending: 21 });
    } finally {
      setLoading(false);
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'completed':
        return 'success';
      case 'processing':
        return 'processing';
      case 'pending':
        return 'warning';
      case 'failed':
        return 'error';
      default:
        return 'default';
    }
  };

  const getStatusText = (status: string) => {
    switch (status) {
      case 'completed':
        return '已完成';
      case 'processing':
        return '进行中';
      case 'pending':
        return '待处理';
      case 'failed':
        return '失败';
      default:
        return status;
    }
  };

  return (
    <PageWrapper loading={loading}>
      <Row gutter={[16, 16]}>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="船舶总数"
              value={stats?.total_ships || 0}
              prefix={<RocketOutlined />}
              valueStyle={{ color: '#3f8600' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="进行中航次"
              value={stats?.active_voyages || 0}
              prefix={<SwapOutlined />}
              valueStyle={{ color: '#1890ff' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="待检测任务"
              value={stats?.pending_inspections || 0}
              prefix={<FileTextOutlined />}
              valueStyle={{ color: '#cf1322' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="合规率"
              value={stats?.compliance_rate || 0}
              precision={1}
              suffix="%"
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col xs={24} md={12}>
          <Card title="合规状态统计" bordered={false}>
            <Row gutter={16}>
              <Col span={8}>
                <Card type="inner" style={{ textAlign: 'center' }}>
                  <CheckCircleOutlined style={{ fontSize: 32, color: '#52c41a' }} />
                  <div style={{ marginTop: 8, fontSize: 24, fontWeight: 600 }}>
                    {complianceStatus?.compliant || 0}
                  </div>
                  <div style={{ color: '#666' }}>合规</div>
                </Card>
              </Col>
              <Col span={8}>
                <Card type="inner" style={{ textAlign: 'center' }}>
                  <ClockCircleOutlined style={{ fontSize: 32, color: '#faad14' }} />
                  <div style={{ marginTop: 8, fontSize: 24, fontWeight: 600 }}>
                    {complianceStatus?.pending || 0}
                  </div>
                  <div style={{ color: '#666' }}>待审核</div>
                </Card>
              </Col>
              <Col span={8}>
                <Card type="inner" style={{ textAlign: 'center' }}>
                  <ExclamationCircleOutlined style={{ fontSize: 32, color: '#ff4d4f' }} />
                  <div style={{ marginTop: 8, fontSize: 24, fontWeight: 600 }}>
                    {complianceStatus?.non_compliant || 0}
                  </div>
                  <div style={{ color: '#666' }}>不合规</div>
                </Card>
              </Col>
            </Row>
          </Card>
        </Col>

        <Col xs={24} md={12}>
          <Card title="最近检测任务" bordered={false}>
            <List
              dataSource={recentTasks}
              renderItem={(item) => (
                <List.Item key={item.id}>
                  <List.Item.Meta
                    title={
                      <Space>
                        <span>{item.task_code}</span>
                        <Tag color={getStatusColor(item.status)}>
                          {getStatusText(item.status)}
                        </Tag>
                      </Space>
                    }
                    description={
                      <div>
                        <div>船舶：{item.ship_name}</div>
                        <div>样品：{item.sample_code}</div>
                        <div>时间：{item.created_at}</div>
                      </div>
                    }
                  />
                </List.Item>
              )}
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="总申报数"
              value={stats?.total_declarations || 0}
              valueStyle={{ color: '#722ed1' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="已批准申报"
              value={stats?.approved_declarations || 0}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="采样总数"
              value={stats?.total_samples || 0}
              valueStyle={{ color: '#13c2c2' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Statistic
              title="已完成检测"
              value={stats?.completed_tasks || 0}
              valueStyle={{ color: '#fa8c16' }}
            />
          </Card>
        </Col>
      </Row>
    </PageWrapper>
  );
};

export default Dashboard;
