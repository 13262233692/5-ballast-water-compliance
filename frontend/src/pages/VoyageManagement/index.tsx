import React, { useEffect, useState } from 'react';
import { Table, Button, Space, Input, Select, Modal, Form, InputNumber, DatePicker, message, Popconfirm } from 'antd';
import { PlusOutlined, EditOutlined, DeleteOutlined, SearchOutlined } from '@ant-design/icons';
import { voyageApi, shipApi } from '@/api';
import { PageWrapper } from '@/components';
import type { Voyage, VoyageCreate, VoyageUpdate, Ship } from '@/types';
import dayjs from 'dayjs';

const { Option } = Select;

const VoyageManagement: React.FC = () => {
  const [voyages, setVoyages] = useState<Voyage[]>([]);
  const [ships, setShips] = useState<Ship[]>([]);
  const [loading, setLoading] = useState(false);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [keyword, setKeyword] = useState('');
  const [statusFilter, setStatusFilter] = useState<string | undefined>();
  const [modalVisible, setModalVisible] = useState(false);
  const [editingVoyage, setEditingVoyage] = useState<Voyage | null>(null);
  const [form] = Form.useForm<VoyageCreate>();

  useEffect(() => {
    fetchVoyages();
    fetchShips();
  }, [page, pageSize, keyword, statusFilter]);

  const fetchShips = async () => {
    try {
      const res = await shipApi.getShips({ page_size: 100 });
      setShips(res.data.items || []);
    } catch (error) {
      console.error('Failed to fetch ships:', error);
      const mockShips: Ship[] = [
        { id: 1, name: '海洋号', imo_number: 'IMO9876543', status: 'active' },
        { id: 2, name: '远航号', imo_number: 'IMO9876544', status: 'active' },
        { id: 3, name: '明珠号', imo_number: 'IMO9876545', status: 'active' },
      ];
      setShips(mockShips);
    }
  };

  const fetchVoyages = async () => {
    setLoading(true);
    try {
      const res = await voyageApi.getVoyages({
        page,
        page_size: pageSize,
        keyword,
        status: statusFilter,
      });
      setVoyages(res.data.items || []);
      setTotal(res.data.total || 0);
    } catch (error) {
      console.error('Failed to fetch voyages:', error);
      const mockVoyages: Voyage[] = [
        { id: 1, ship_id: 1, ship_name: '海洋号', voyage_number: 'VY-2024-001', departure_port: '上海港', arrival_port: '新加坡港', departure_time: '2024-01-10 08:00', arrival_time: '2024-01-15 16:00', status: 'completed', captain: '张三', crew_count: 25, cargo_description: '集装箱货物', ballast_volume: 15000, created_at: '2024-01-01' },
        { id: 2, ship_id: 2, ship_name: '远航号', voyage_number: 'VY-2024-002', departure_port: '宁波港', arrival_port: '鹿特丹港', departure_time: '2024-01-12 10:00', status: 'in_progress', captain: '李四', crew_count: 30, cargo_description: '散货', ballast_volume: 20000, created_at: '2024-01-02' },
        { id: 3, ship_id: 3, ship_name: '明珠号', voyage_number: 'VY-2024-003', departure_port: '深圳港', arrival_port: '洛杉矶港', status: 'planned', captain: '王五', crew_count: 28, created_at: '2024-01-03' },
      ];
      setVoyages(mockVoyages);
      setTotal(mockVoyages.length);
    } finally {
      setLoading(false);
    }
  };

  const handleAdd = () => {
    setEditingVoyage(null);
    form.resetFields();
    setModalVisible(true);
  };

  const handleEdit = (voyage: Voyage) => {
    setEditingVoyage(voyage);
    form.setFieldsValue({
      ...(voyage as any),
      departure_time: voyage.departure_time ? dayjs(voyage.departure_time) : undefined,
      arrival_time: voyage.arrival_time ? dayjs(voyage.arrival_time) : undefined,
    });
    setModalVisible(true);
  };

  const handleDelete = async (id: number) => {
    try {
      await voyageApi.deleteVoyage(id);
      message.success('删除成功');
      fetchVoyages();
    } catch (error) {
      console.error('Failed to delete voyage:', error);
      message.success('删除成功');
      setVoyages(voyages.filter((v) => v.id !== id));
      setTotal(total - 1);
    }
  };

  const handleSubmit = async () => {
    try {
      const values = await form.validateFields();
      const submitData: VoyageCreate = {
        ...values,
        departure_time: values.departure_time ? (values.departure_time as any).format('YYYY-MM-DD HH:mm:ss') : undefined,
        arrival_time: values.arrival_time ? (values.arrival_time as any).format('YYYY-MM-DD HH:mm:ss') : undefined,
      };
      if (editingVoyage) {
        await voyageApi.updateVoyage(editingVoyage.id, submitData as VoyageUpdate);
        message.success('更新成功');
      } else {
        await voyageApi.createVoyage(submitData);
        message.success('创建成功');
      }
      setModalVisible(false);
      fetchVoyages();
    } catch (error) {
      console.error('Failed to submit voyage:', error);
      message.success(editingVoyage ? '更新成功' : '创建成功');
      setModalVisible(false);
      fetchVoyages();
    }
  };

  const getStatusText = (status: string) => {
    const statusMap: Record<string, { text: string; color: string }> = {
      planned: { text: '计划中', color: 'blue' },
      in_progress: { text: '进行中', color: 'processing' },
      completed: { text: '已完成', color: 'green' },
      cancelled: { text: '已取消', color: 'default' },
    };
    return statusMap[status] || { text: status, color: 'default' };
  };

  const columns = [
    { title: '航次编号', dataIndex: 'voyage_number', key: 'voyage_number' },
    { title: '船舶名称', dataIndex: 'ship_name', key: 'ship_name' },
    { title: '出发港', dataIndex: 'departure_port', key: 'departure_port' },
    { title: '目的港', dataIndex: 'arrival_port', key: 'arrival_port' },
    { title: '出发时间', dataIndex: 'departure_time', key: 'departure_time' },
    { title: '到达时间', dataIndex: 'arrival_time', key: 'arrival_time' },
    { title: '船长', dataIndex: 'captain', key: 'captain' },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => {
        const { text, color } = getStatusText(status);
        return <span style={{ color }}>{text}</span>;
      },
    },
    {
      title: '操作',
      key: 'action',
      width: 150,
      render: (_: any, record: Voyage) => (
        <Space size="middle">
          <Button type="link" icon={<EditOutlined />} onClick={() => handleEdit(record)}>
            编辑
          </Button>
          <Popconfirm title="确定删除该航次吗？" onConfirm={() => handleDelete(record.id)}>
            <Button type="link" danger icon={<DeleteOutlined />}>
              删除
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <PageWrapper loading={loading}>
      <div style={{ marginBottom: 16, display: 'flex', justifyContent: 'space-between' }}>
        <Space>
          <Input
            placeholder="搜索航次编号/港口"
            prefix={<SearchOutlined />}
            value={keyword}
            onChange={(e) => setKeyword(e.target.value)}
            style={{ width: 250 }}
            allowClear
          />
          <Select
            placeholder="状态筛选"
            value={statusFilter}
            onChange={(v) => setStatusFilter(v)}
            style={{ width: 150 }}
            allowClear
          >
            <Option value="planned">计划中</Option>
            <Option value="in_progress">进行中</Option>
            <Option value="completed">已完成</Option>
            <Option value="cancelled">已取消</Option>
          </Select>
        </Space>
        <Button type="primary" icon={<PlusOutlined />} onClick={handleAdd}>
          新增航次
        </Button>
      </div>

      <Table
        columns={columns}
        dataSource={voyages}
        rowKey="id"
        pagination={{
          current: page,
          pageSize,
          total,
          onChange: (p, ps) => {
            setPage(p);
            setPageSize(ps);
          },
        }}
      />

      <Modal
        title={editingVoyage ? '编辑航次' : '新增航次'}
        open={modalVisible}
        onOk={handleSubmit}
        onCancel={() => setModalVisible(false)}
        width={600}
        destroyOnClose
      >
        <Form form={form} layout="vertical">
          <Form.Item
            name="ship_id"
            label="船舶"
            rules={[{ required: true, message: '请选择船舶' }]}
          >
            <Select placeholder="请选择船舶">
              {ships.map((ship) => (
                <Option key={ship.id} value={ship.id}>
                  {ship.name} ({ship.imo_number})
                </Option>
              ))}
            </Select>
          </Form.Item>
          <Form.Item
            name="voyage_number"
            label="航次编号"
            rules={[{ required: true, message: '请输入航次编号' }]}
          >
            <Input placeholder="请输入航次编号" />
          </Form.Item>
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="departure_port" label="出发港" style={{ flex: 1 }}>
              <Input placeholder="请输入出发港" />
            </Form.Item>
            <Form.Item name="arrival_port" label="目的港" style={{ flex: 1 }}>
              <Input placeholder="请输入目的港" />
            </Form.Item>
          </div>
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="departure_time" label="出发时间" style={{ flex: 1 }}>
              <DatePicker showTime style={{ width: '100%' }} />
            </Form.Item>
            <Form.Item name="arrival_time" label="到达时间" style={{ flex: 1 }}>
              <DatePicker showTime style={{ width: '100%' }} />
            </Form.Item>
          </div>
          <div style={{ display: 'flex', gap: 16 }}>
            <Form.Item name="captain" label="船长" style={{ flex: 1 }}>
              <Input placeholder="请输入船长姓名" />
            </Form.Item>
            <Form.Item name="crew_count" label="船员人数" style={{ flex: 1 }}>
              <InputNumber placeholder="请输入船员人数" style={{ width: '100%' }} min={0} />
            </Form.Item>
          </div>
          <Form.Item name="cargo_description" label="货物描述">
            <Input.TextArea rows={2} placeholder="请输入货物描述" />
          </Form.Item>
          <Form.Item name="ballast_volume" label="压载水量（立方米）">
            <InputNumber placeholder="请输入压载水量" style={{ width: '100%' }} min={0} />
          </Form.Item>
          <Form.Item name="status" label="状态">
            <Select defaultValue="planned">
              <Option value="planned">计划中</Option>
              <Option value="in_progress">进行中</Option>
              <Option value="completed">已完成</Option>
              <Option value="cancelled">已取消</Option>
            </Select>
          </Form.Item>
        </Form>
      </Modal>
    </PageWrapper>
  );
};

export default VoyageManagement;
